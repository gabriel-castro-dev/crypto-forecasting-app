"""Investment funds of a portfolio: import of the bank statement, entries and position."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from postgrest.exceptions import APIError

from app.market_data.fund_names import match_fund
from app.portfolio.b3_format import normalize
from app.portfolio.fund_import import FundImportPlan, plan_fund_import
from app.portfolio.funds import (
    FundMovement,
    FundMovementKind,
    FundPosition,
    FundProfile,
    FundsBook,
    FundTaxRule,
)
from app.portfolio.inter_funds import FundStatement
from app.repositories.errors import UNIQUE_VIOLATION
from app.repositories.fund_quotes_repository import FundQuotesRepository
from app.repositories.funds_repository import FundsRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.schemas import funds as out
from app.services.portfolio_service import NotFoundError, PortfolioError

_BRASILIA = timezone(timedelta(hours=-3))
# Folga para achar a última cota antes do primeiro movimento.
_QUOTE_LOOKBACK = timedelta(days=15)
_UNKNOWN_FUND = "Não encontramos este CNPJ entre os fundos abertos da CVM."


@dataclass(frozen=True, slots=True)
class FundImport:
    """Statements already compared with the portfolio."""

    statements: list[FundStatement]
    plan: FundImportPlan
    names: list[str]
    funds: dict[str, dict]  # cadastro da CVM, pelo nome do extrato
    candidates: dict[str, list[dict]]


class FundsService:
    def __init__(
        self,
        portfolios: PortfolioRepository,
        funds: FundsRepository,
        registry: FundQuotesRepository,
        today: date | None = None,
    ):
        self._portfolios = portfolios
        self._funds = funds
        self._registry = registry
        self._today = today or datetime.now(_BRASILIA).date()

    # Tela

    def book(self, portfolio_id: str) -> FundsBook:
        """The funds of a portfolio, as an ``OffExchangeBook``."""
        return self._book(self._funds.movements(portfolio_id), portfolio_id)

    def overview(self, portfolio_id: str) -> out.PortfolioFundsOut:
        self._require(portfolio_id)
        book = self.book(portfolio_id)
        positions = sorted(book.details(self._today), key=lambda p: p.gross, reverse=True)
        return out.PortfolioFundsOut(
            totals=_totals(positions),
            funds=[
                _fund_row(position, book, [] if position.profile else self._candidates(position))
                for position in positions
            ],
        )

    def search(self, text: str) -> list[out.FundOptionOut]:
        """Funds of CVM by CNPJ or part of the name, the closest first."""
        cnpj = _clean_cnpj(text)
        if len(cnpj) == 14 and cnpj[-2:].isdigit():
            found = self._registry.find([cnpj])
            if found:
                return [out.FundOptionOut.model_validate(row) for row in found]
        match, close = match_fund(text, self._registry.search(text))
        return [out.FundOptionOut.model_validate(row) for row in ([match] if match else close)]

    # Escrita

    def add(self, portfolio_id: str, payload: out.NewFundMovementIn) -> out.FundMovementOut:
        """Store an entry. Repeating the key gives back the same one.

        Raises:
            PortfolioError: When the fund or the money is not there, or the key was used in
                another entry.
        """
        self._require(portfolio_id, writing=True)
        entry = self._entry(payload)
        key = payload.idempotency_key and str(payload.idempotency_key)
        stored = key and self._funds.find_by_key(portfolio_id, key)
        if not stored:
            if entry.kind is FundMovementKind.REDEMPTION:
                self._check_redemption(portfolio_id, entry)
            try:
                return _movement_row(self._funds.add(portfolio_id, entry, key))
            except APIError as error:
                if error.code != UNIQUE_VIOLATION:
                    raise
                # O primeiro envio de um toque duplo pode ter acabado de gravar.
                stored = self._funds.find_by_key(portfolio_id, key)
        if not stored or (stored.kind, stored.gross) != (entry.kind, entry.gross):
            raise PortfolioError("Este envio já foi usado em outro lançamento. Revise e tente.")
        return _movement_row(stored)

    def delete(self, portfolio_id: str, movement_id: str) -> None:
        self._require(portfolio_id, writing=True)
        if not self._funds.delete_typed(portfolio_id, movement_id):
            raise NotFoundError("Lançamento não encontrado.")

    def identify(self, portfolio_id: str, choices: list[out.FundChoiceIn]) -> int:
        """Answer which fund of CVM a name is, after the import."""
        self._require(portfolio_id, writing=True)
        chosen = self._chosen(choices)
        return self._funds.identify(
            portfolio_id, {name: fund["cnpj"] for name, fund in chosen.items()}
        )

    # Importação, chamada por PortfolioImportService

    def plan_import(
        self,
        portfolio_id: str,
        statements: list[FundStatement],
        choices: Iterable[out.FundChoiceIn],
    ) -> FundImport:
        """Compare the statements with the portfolio, writing nothing."""
        movements = self._funds.movements(portfolio_id)
        balances = self._funds.balances(portfolio_id)
        answered = {row.fund_name: row.cnpj for row in [*movements, *balances] if row.cnpj}
        profiles = {row["cnpj"]: row for row in self._registry.find(set(answered.values()))}
        funds = {name: profiles[cnpj] for name, cnpj in answered.items() if cnpj in profiles}
        funds |= self._chosen(choices)
        rows = [row for s in statements for row in [*s.movements, *s.balances]]
        names = list(dict.fromkeys(row.fund_name for row in rows))
        candidates = {}
        for name in names:
            if name not in funds:
                match, candidates[name] = match_fund(name, self._registry.search(name))
                if match:
                    funds[name] = match
        plan = plan_fund_import(
            statements, movements, balances, {name: row["cnpj"] for name, row in funds.items()}
        )
        return FundImport(statements, plan, names, funds, candidates)

    def describe_import(self, found: FundImport) -> list[out.ImportFundOut]:
        return [self._import_row(name, found) for name in found.names]

    def save_import(
        self, portfolio_id: str, found: FundImport, rejected: int, batch_id: str | None
    ) -> dict:
        """Write the import, in the batch of the spreadsheet sent together when there is one."""
        if found.plan.is_empty:
            return {"batch_id": batch_id, "imported": 0}
        return self._funds.save_import(portfolio_id, found.plan, rejected, batch_id)

    # Partes

    def _book(self, movements: list[FundMovement], portfolio_id: str) -> FundsBook:
        balances = self._funds.balances(portfolio_id)
        cnpjs = {row.cnpj for row in [*movements, *balances] if row.cnpj}
        profiles = {
            row["cnpj"]: FundProfile(row["cnpj"], row["name"], FundTaxRule(row["tax_rule"]))
            for row in self._registry.find(cnpjs)
        }
        days = [row.day for row in [*movements, *balances]]
        days += [row.period_start for row in balances if row.period_start]
        start = min(days, default=self._today) - _QUOTE_LOOKBACK
        return FundsBook(movements, balances, self._registry.quotes(cnpjs, start), profiles)

    def _require(self, portfolio_id: str, writing: bool = False) -> None:
        portfolio = self._portfolios.find(portfolio_id)
        if portfolio is None:
            raise NotFoundError("Carteira não encontrada.")
        if writing and portfolio.get("kind") == "simulated":
            raise PortfolioError("A carteira simulada só muda com ordens simuladas.")

    def _entry(self, payload: out.NewFundMovementIn) -> FundMovement:
        day = payload.trade_date or self._today
        if day > self._today:
            raise PortfolioError("A data não pode ser depois de hoje.")
        if payload.cnpj:
            fund = self._fund_of(payload.cnpj)
        else:
            fund, _ = match_fund(payload.fund_name, self._registry.search(payload.fund_name))
        return FundMovement(
            fund_name=payload.fund_name or fund["name"][:160],
            cnpj=fund["cnpj"] if fund else None,
            kind=FundMovementKind(payload.kind),
            day=day,
            gross=payload.amount,
            is_manual=True,
        )

    def _check_redemption(self, portfolio_id: str, entry: FundMovement) -> None:
        held = next(
            (
                position
                for position in self.book(portfolio_id).details(entry.day)
                if entry.cnpj == position.key
                or normalize(entry.fund_name) == normalize(position.fund_name)
            ),
            None,
        )
        if held is None:
            raise PortfolioError("Não há aplicação neste fundo até esta data.")
        if entry.gross > held.gross:
            raise PortfolioError("O resgate é maior que o valor que você tinha neste fundo.")

    def _candidates(self, position: FundPosition) -> list[dict]:
        match, close = match_fund(position.fund_name, self._registry.search(position.fund_name))
        # O cadastro pode ter chegado depois da importação: aí há uma opção só.
        return [match] if match else close

    def _chosen(self, choices: Iterable[out.FundChoiceIn]) -> dict[str, dict]:
        return {choice.fund_name: self._fund_of(choice.cnpj) for choice in choices}

    def _fund_of(self, cnpj: str) -> dict:
        found = self._registry.find([_clean_cnpj(cnpj)])
        if not found:
            raise PortfolioError(_UNKNOWN_FUND)
        return found[0]

    def _import_row(self, name: str, found: FundImport) -> out.ImportFundOut:
        fund = found.funds.get(name)
        new = sum(row.fund_name == name for row in found.plan.movements)
        lines = sum(row.fund_name == name for s in found.statements for row in s.movements)
        balances = [row for s in found.statements for row in s.balances if row.fund_name == name]
        balance = max(balances, key=lambda row: row.day, default=None)
        return out.ImportFundOut(
            fund_name=name,
            cnpj=fund and fund["cnpj"],
            official_name=fund and fund["name"],
            candidates=[
                out.FundOptionOut.model_validate(row) for row in found.candidates.get(name, [])
            ],
            new=new,
            existing=lines - new,
            is_new_balance=any(row.fund_name == name for row in found.plan.balances),
            balance_date=balance and balance.day,
            units=balance and balance.units,
            gross=balance and balance.gross,
            net=balance and balance.net,
        )


def _clean_cnpj(text: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", text.upper())


def _fund_row(position: FundPosition, book: FundsBook, candidates: list[dict]) -> out.FundOut:
    profile, invested = position.profile, position.invested
    result = None if invested is None else position.gross - invested
    return out.FundOut(
        key=position.key,
        name=profile.name if profile else position.fund_name,
        statement_name=position.fund_name,
        cnpj=profile and profile.cnpj,
        tax_rule=profile.tax_rule if profile else FundTaxRule.UNKNOWN,
        units=position.units,
        quota=position.quota,
        quota_source=position.quota_source,
        value_date=position.value_date,
        value_basis=position.basis,
        invested=invested,
        gross=position.gross,
        income_tax=position.income_tax,
        iof=position.iof,
        net=position.net,
        tax_source=position.tax_source,
        result=result,
        result_pct=_percent(result, invested),
        has_missing_history=position.has_missing_history,
        candidates=[out.FundOptionOut.model_validate(row) for row in candidates],
        movements=[_movement_row(row) for row in book.movements_of(position.key)],
    )


def _totals(positions: list[FundPosition]) -> out.FundTotalsOut:
    gross = sum((position.gross for position in positions), Decimal(0))
    invested = _sum_known([position.invested for position in positions])
    net = _sum_known([position.net for position in positions])
    result = None if invested is None else gross - invested
    return out.FundTotalsOut(
        gross=gross,
        invested=invested,
        taxes=None if net is None else gross - net,
        net=net,
        result=result,
        result_pct=_percent(result, invested),
    )


def _sum_known(values: list[Decimal | None]) -> Decimal | None:
    return None if None in values else sum(values, Decimal(0))


def _percent(result: Decimal | None, invested: Decimal | None) -> float | None:
    return round(float(result / invested) * 100, 4) if invested else None


def _movement_row(row: FundMovement) -> out.FundMovementOut:
    return out.FundMovementOut(
        id=row.id,
        fund_name=row.fund_name,
        cnpj=row.cnpj,
        kind=row.kind,
        trade_date=row.day,
        units=row.units,
        quota=row.quota,
        gross=row.gross,
        iof=row.iof,
        income_tax=row.income_tax,
        source="manual" if row.is_manual else "statement",
    )
