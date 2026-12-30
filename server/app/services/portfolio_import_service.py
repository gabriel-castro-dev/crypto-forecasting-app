"""Preview and import of B3 reports and fund statements, kept only in memory."""

import threading
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from postgrest.exceptions import APIError

from app.market_data.models import Market
from app.portfolio.b3_format import RENAMED
from app.portfolio.b3_statement import RejectedRow, Statement, StatementError, read_statement
from app.portfolio.fixed_income import PaperMovement
from app.portfolio.fixed_income_import import plan_fixed_income
from app.portfolio.importing import ImportPlan, plan_import
from app.portfolio.inter_funds import FundStatement, read_fund_statement
from app.repositories.assets_repository import AssetsRepository
from app.repositories.errors import is_missing_table
from app.repositories.fixed_income_repository import FixedIncomeRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.schemas import portfolio as out
from app.schemas.funds import FundChoiceIn
from app.services.funds_service import FundImport, FundsService
from app.services.portfolio_service import (
    PortfolioError,
    PortfolioService,
    unrecognized_rows,
)

_BRASILIA = timezone(timedelta(hours=-3))
# Abrir uma planilha usa dezenas de MB e o servidor gratuito tem 512: uma por vez.
_reading = threading.Lock()
_NO_FIXED_INCOME = "Renda fixa: ainda não disponível no app. Importe o arquivo de novo mais tarde"

_NO_FUNDS = (
    "O app ainda não recebe extrato de fundos. O problema não é o seu arquivo: envie-o de novo "
    "mais tarde."
)


@dataclass(frozen=True, slots=True)
class UploadedFile:
    name: str
    content: bytes


class PortfolioImportService:
    def __init__(
        self,
        portfolios: PortfolioRepository,
        assets: AssetsRepository,
        service: PortfolioService,
        fixed_income: FixedIncomeRepository,
        funds: FundsService,
        today: date | None = None,
    ):
        self._portfolios = portfolios
        self._assets = assets
        self._service = service
        self._fixed_income = fixed_income
        self._funds = funds
        self._today = today or datetime.now(_BRASILIA).date()

    def preview(
        self,
        portfolio_id: str,
        files: list[UploadedFile],
        resolutions: list[out.ResolutionIn],
        fund_choices: Sequence[FundChoiceIn] = (),
    ) -> out.ImportPreviewOut:
        """Tell what the files would add, writing nothing."""
        self._service.require_real(portfolio_id)
        papers = self._paper_movements(portfolio_id)
        reports, statements, fund_statements = self._read(files, papers is not None)
        chosen = self._service.chosen_assets(resolutions)
        plan = self._plan(portfolio_id, statements, chosen, papers)
        funds = self._plan_funds(portfolio_id, reports, fund_statements, fund_choices)
        symbols = {
            row["id"]: row["symbol"] for row in self._assets.find_by_ids(set(plan.assets.values()))
        }
        return out.ImportPreviewOut(
            files=reports,
            new=len(plan.new),
            existing=plan.existing,
            unrecognized=len(plan.pending),
            lines=[
                out.ImportLineOut(
                    trade_date=t.trade_date,
                    kind=t.kind,
                    symbol=symbols[t.asset_id],
                    quantity=t.quantity,
                    price=t.price,
                    amount=t.amount,
                    possible_duplicate_of=plan.lookalikes.get(t.fingerprint),
                )
                for t in sorted(plan.new, key=lambda t: t.trade_date, reverse=True)
            ],
            unrecognized_symbols=unrecognized_rows(plan.unknown),
            fixed_income=_fixed_income_preview(plan),
            funds=self._funds.describe_import(funds) if funds else [],
        )

    def run(
        self,
        portfolio_id: str,
        files: list[UploadedFile],
        resolutions: list[out.ResolutionIn],
        fund_choices: Sequence[FundChoiceIn] = (),
    ) -> out.ImportResultOut:
        """Write what the preview showed. One refused file refuses the whole import.

        Raises:
            PortfolioError: When some file cannot be used.
        """
        self._service.require_real(portfolio_id)
        papers = self._paper_movements(portfolio_id)
        reports, statements, fund_statements = self._read(files, papers is not None)
        funds = self._plan_funds(portfolio_id, reports, fund_statements, fund_choices)
        refused = next((report.error for report in reports if report.error), None)
        if refused:
            raise PortfolioError(refused)
        chosen = self._service.chosen_assets(resolutions)
        plan = self._plan(portfolio_id, statements, chosen, papers)
        rejected = sum(len(report.rejected) for report in reports)
        has_funds = funds is not None and not funds.plan.is_empty
        # Uma chamada só, que é uma transação: ou entra tudo, ou não entra nada.
        saved = {"batch_id": None, "imported": 0}
        if not plan.is_empty:
            saved = self._portfolios.save_import(
                portfolio_id, plan, rejected, funds.plan if has_funds else None
            )
        elif has_funds:
            stored = self._funds.save_import(portfolio_id, funds, rejected)
            saved |= {"batch_id": stored["batch_id"], "funds": stored["imported"]}
        # A resposta vale também para o que ficou esperando de importações anteriores.
        self._portfolios.resolve_symbols(portfolio_id, chosen)
        return out.ImportResultOut(
            batch_id=saved["batch_id"],
            imported=max(saved["imported"] - len(plan.pending), 0),
            fixed_income_imported=saved.get("fixed_income", 0),
            existing=plan.existing,
            unrecognized=len(plan.pending),
            rejected=rejected,
            fund_movements=saved.get("funds", 0),
        )

    def _paper_movements(self, portfolio_id: str) -> list[PaperMovement] | None:
        """``None`` while the migration of fixed income is not applied."""
        try:
            return self._fixed_income.movements(portfolio_id)
        except APIError as error:
            if not is_missing_table(error):
                raise
            return None

    def _plan_funds(
        self,
        portfolio_id: str,
        reports: list[out.ImportFileOut],
        statements: list[FundStatement],
        choices: Sequence[FundChoiceIn],
    ) -> FundImport | None:
        """``None`` without statements. While the migration of funds is not applied, their
        files are refused in ``reports``, and the other files can go without them."""
        if not statements:
            return None
        try:
            return self._funds.plan_import(portfolio_id, statements, choices)
        except APIError as error:
            if not is_missing_table(error):
                raise
        for report in reports:
            if report.report_type == "funds":
                report.error = _NO_FUNDS
        return None

    def _plan(
        self,
        portfolio_id: str,
        statements: list[Statement],
        chosen: dict[str, int],
        papers: list[PaperMovement] | None,
    ) -> ImportPlan:
        symbols = {t.source_symbol for s in statements for t in s.transactions}
        symbols |= {symbol for s in statements for symbol in s.holdings}
        symbols |= {RENAMED[symbol] for symbol in symbols if symbol in RENAMED}
        registry = self._assets.find_by_symbols(Market.B3, symbols)
        plan = plan_import(
            statements,
            self._portfolios.transactions(portfolio_id),
            {row["symbol"]: row["id"] for row in registry},
            chosen,
        )
        if papers is not None:
            plan.fixed_income = plan_fixed_income(statements, papers)
        return plan

    def _read(
        self, files: list[UploadedFile], has_fixed_income: bool
    ) -> tuple[list[out.ImportFileOut], list[Statement], list[FundStatement]]:
        reports, statements, fund_statements = [], [], []
        for file in files:
            is_pdf = file.name.lower().endswith(".pdf")
            try:
                with _reading:
                    if is_pdf:
                        fund_statement = read_fund_statement(file.name, file.content, self._today)
                    else:
                        statement = read_statement(file.name, file.content, self._today)
            except StatementError as error:
                reports.append(out.ImportFileOut(file_name=file.name, error=str(error)))
                continue
            if is_pdf:
                fund_statements.append(fund_statement)
                reports.append(
                    out.ImportFileOut(
                        file_name=file.name,
                        report_type="funds",
                        rejected=_rejected(fund_statement.rejected),
                    )
                )
                continue
            statements.append(statement)
            left_out = [
                out.ImportLeftOutOut(reason=reason, count=entry.count, rows=entry.rows)
                for reason, entry in statement.left_out.items()
            ]
            papers = len(statement.paper_movements) + len(statement.paper_holdings)
            if papers and not has_fixed_income:
                left_out.append(
                    out.ImportLeftOutOut(reason=_NO_FIXED_INCOME, count=papers, rows=[])
                )
            reports.append(
                out.ImportFileOut(
                    file_name=file.name,
                    report_type=statement.report,
                    ignored=sum(entry.count for entry in left_out),
                    left_out=left_out,
                    rejected=_rejected(statement.rejected),
                )
            )
        return reports, statements, fund_statements


def _rejected(rows: list[RejectedRow]) -> list[out.ImportRowErrorOut]:
    return [out.ImportRowErrorOut(row=r.row, reason=r.reason) for r in rows]


def _fixed_income_preview(plan: ImportPlan) -> out.ImportFixedIncomeOut | None:
    found = plan.fixed_income
    if found is None:
        return None
    return out.ImportFixedIncomeOut(
        new=len(found.new),
        existing=found.existing,
        reported=len(found.reports),
        lines=[
            out.ImportPaperLineOut(
                movement_date=movement.movement_date,
                kind=movement.kind.value,
                code=movement.code,
                name=found.papers[movement.code].name,
                amount=movement.amount,
            )
            for movement in sorted(found.new, key=lambda m: m.movement_date, reverse=True)
        ],
    )
