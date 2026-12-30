"""Fixed income of a portfolio: what the screen shows and what the person types."""

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from postgrest.exceptions import APIError

from app.market_data.models import Benchmark
from app.portfolio.b3_format import normalize
from app.portfolio.fixed_income import (
    FixedIncomeBook,
    MovementKind,
    Paper,
    PaperHolding,
    PaperKind,
    PaperMovement,
    held_quantity,
    missing_quantity,
)
from app.portfolio.off_exchange import ValueBasis
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.errors import UNIQUE_VIOLATION
from app.repositories.fixed_income_repository import FixedIncomeRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.schemas import fixed_income as out
from app.services.portfolio_service import NotFoundError, PortfolioError

_BRASILIA = timezone(timedelta(hours=-3))
_ZERO = Decimal(0)
_UNIT = Decimal("1e-8")


class FixedIncomeService:
    def __init__(
        self,
        fixed_income: FixedIncomeRepository,
        portfolios: PortfolioRepository,
        benchmarks: BenchmarksRepository,
        today: date | None = None,
    ):
        self._fixed_income = fixed_income
        self._portfolios = portfolios
        self._benchmarks = benchmarks
        self._today = today or datetime.now(_BRASILIA).date()

    def book(self, portfolio_id: str) -> FixedIncomeBook:
        """The fixed income of a portfolio, for whoever adds up the wealth.

        Raises:
            APIError: With ``is_missing_table`` while the migration is not applied.
        """
        movements = self._fixed_income.movements(portfolio_id)
        cdi = []
        if movements:
            rows = self._benchmarks.history(Benchmark.CDI, movements[0].movement_date)
            cdi = [(date.fromisoformat(row["date"]), float(row["value"])) for row in rows]
        return FixedIncomeBook(
            self._fixed_income.papers(portfolio_id),
            movements,
            self._fixed_income.reports(portfolio_id),
            cdi,
        )

    def overview(self, portfolio_id: str) -> out.FixedIncomeOut:
        self._require(portfolio_id)
        book = self.book(portfolio_id)
        holdings = book.holdings(self._today)
        at_cost = [h.value for h in holdings if h.basis is ValueBasis.COST]
        return out.FixedIncomeOut(
            totals=out.FixedIncomeTotalsOut(
                value=sum((h.value for h in holdings), _ZERO),
                invested=sum((h.invested for h in holdings if h.invested is not None), _ZERO),
                gain=sum((h.gain for h in holdings if h.gain is not None), _ZERO),
                estimated_tax=sum((h.tax.iof + h.tax.income_tax for h in holdings if h.tax), _ZERO),
                at_cost=sum(at_cost, _ZERO),
                at_cost_count=len(at_cost),
            ),
            papers=[_paper_row(h) for h in holdings],
            missing_history=[
                out.MissingHistoryOut(code=m.paper.code, name=m.paper.name, quantity=m.quantity)
                for m in book.missing_history()
            ],
        )

    def movements(self, portfolio_id: str) -> list[out.PaperMovementOut]:
        """Newest first, including those of papers already redeemed."""
        self._require(portfolio_id)
        papers = {paper.code: paper for paper in self._fixed_income.papers(portfolio_id)}
        return [
            _movement_row(movement, papers[movement.code])
            for movement in reversed(self._fixed_income.movements(portfolio_id))
        ]

    def add(self, portfolio_id: str, payload: out.NewPaperIn) -> out.PaperOut:
        """Store a paper with its first application. Repeating the key gives the same one.

        Raises:
            PortfolioError: When the date is in the future.
        """
        self._require(portfolio_id, writing=True)
        self._refuse_future(payload.applied_on)
        # A chave do envio também dá o código: repetir o envio não cria outro papel.
        code = normalize(payload.code).upper() if payload.code else None
        quantity = payload.quantity or payload.amount
        paper = Paper(
            code=code or f"MANUAL-{payload.idempotency_key.hex[:12].upper()}",
            kind=payload.kind,
            **_terms(payload),
        )
        application = PaperMovement(
            code=paper.code,
            kind=MovementKind.APPLICATION,
            movement_date=payload.applied_on,
            quantity=quantity,
            unit_price=payload.amount / quantity,
            amount=payload.amount,
            idempotency_key=str(payload.idempotency_key),
        )
        return self._row(
            portfolio_id, self._fixed_income.add_paper(portfolio_id, paper, application)
        )

    def update(self, portfolio_id: str, paper_id: str, payload: out.PaperTermsIn) -> out.PaperOut:
        """Replace the terms of a paper, imported or not. An import never undoes this."""
        self._require(portfolio_id, writing=True)
        paper = self._paper(portfolio_id, paper_id)
        self._fixed_income.update_paper(portfolio_id, replace(paper, **_terms(payload)))
        return self._row(portfolio_id, paper_id)

    def delete(self, portfolio_id: str, paper_id: str) -> None:
        self._require(portfolio_id, writing=True)
        if not self._fixed_income.delete_paper(portfolio_id, paper_id):
            raise NotFoundError("Papel não encontrado.")

    def add_movement(
        self, portfolio_id: str, paper_id: str, payload: out.NewPaperMovementIn
    ) -> out.PaperMovementOut:
        """Store a movement. Repeating the key gives back the one already stored."""
        self._require(portfolio_id, writing=True)
        paper = self._paper(portfolio_id, paper_id)
        key = str(payload.idempotency_key)
        if stored := self._by_key(portfolio_id, key):
            return _movement_row(stored, paper)
        others = self._movements_of(portfolio_id, paper)
        movement = replace(self._movement(paper, payload, others), idempotency_key=key)
        try:
            movement_id = self._fixed_income.add_movement(portfolio_id, paper_id, movement)
        except APIError as error:
            # O primeiro envio de um toque duplo acabou de gravar.
            stored = error.code == UNIQUE_VIOLATION and self._by_key(portfolio_id, key)
            if not stored:
                raise
            return _movement_row(stored, paper)
        return _movement_row(replace(movement, id=movement_id), paper)

    def update_movement(
        self, portfolio_id: str, movement_id: str, payload: out.PaperMovementIn
    ) -> out.PaperMovementOut:
        """Correct a movement, imported or not. The same file does not bring it back."""
        self._require(portfolio_id, writing=True)
        movements = self._fixed_income.movements(portfolio_id)
        current = next((m for m in movements if m.id == movement_id), None)
        if current is None:
            raise NotFoundError("Movimento não encontrado.")
        paper = next(p for p in self._fixed_income.papers(portfolio_id) if p.code == current.code)
        others = [m for m in movements if m.code == current.code and m.id != movement_id]
        changed = self._movement(paper, payload, others)
        changed = replace(changed, id=movement_id, source=current.source)
        self._fixed_income.update_movement(portfolio_id, changed)
        return _movement_row(changed, paper)

    def delete_movement(self, portfolio_id: str, movement_id: str) -> None:
        self._require(portfolio_id, writing=True)
        if not self._fixed_income.delete_movement(portfolio_id, movement_id):
            raise NotFoundError("Movimento não encontrado.")

    def _movement(
        self, paper: Paper, payload: out.PaperMovementIn, others: list[PaperMovement]
    ) -> PaperMovement:
        """The movement typed, checked against the other movements of the paper."""
        self._refuse_future(payload.movement_date)
        kind, quantity = MovementKind(payload.kind), payload.quantity
        if kind is MovementKind.INTEREST:
            quantity = _ZERO
        elif quantity is None and kind is MovementKind.REDEMPTION:
            quantity = held_quantity(m for m in others if m.movement_date <= payload.movement_date)
            if not quantity:
                raise PortfolioError("Não há nada aplicado neste papel nessa data.")
        elif quantity is None:
            first = next((m for m in others if m.amount and m.quantity), None)
            price = first.amount / first.quantity if first else Decimal(1)
            quantity = (payload.amount / price).quantize(_UNIT)
        movement = PaperMovement(
            code=paper.code,
            kind=kind,
            movement_date=payload.movement_date,
            quantity=quantity,
            unit_price=payload.amount / quantity if quantity else None,
            amount=payload.amount,
        )
        if missing_quantity([*others, movement]) > missing_quantity(others):
            raise PortfolioError("O resgate é maior que o aplicado neste papel nessa data.")
        return movement

    def _by_key(self, portfolio_id: str, key: str) -> PaperMovement | None:
        movements = self._fixed_income.movements(portfolio_id)
        return next((m for m in movements if m.idempotency_key == key), None)

    def _movements_of(self, portfolio_id: str, paper: Paper) -> list[PaperMovement]:
        return [m for m in self._fixed_income.movements(portfolio_id) if m.code == paper.code]

    def _paper(self, portfolio_id: str, paper_id: str) -> Paper:
        papers = self._fixed_income.papers(portfolio_id)
        paper = next((p for p in papers if p.id == paper_id), None)
        if paper is None:
            raise NotFoundError("Papel não encontrado.")
        return paper

    def _row(self, portfolio_id: str, paper_id: str) -> out.PaperOut:
        """The paper as the screen shows it, even after it was all redeemed."""
        holdings = self.book(portfolio_id).holdings(self._today)
        holding = next((h for h in holdings if h.paper.id == paper_id), None)
        if holding is None:
            paper = self._paper(portfolio_id, paper_id)
            holding = PaperHolding.closed(paper, self._today)
        return _paper_row(holding)

    def _refuse_future(self, day: date) -> None:
        if day > self._today:
            raise PortfolioError("A data não pode ser no futuro.")

    def _require(self, portfolio_id: str, writing: bool = False) -> None:
        portfolio = self._portfolios.find(portfolio_id)
        if portfolio is None:
            raise NotFoundError("Carteira não encontrada.")
        if writing and portfolio["kind"] == "simulated":
            raise PortfolioError("A carteira simulada só muda com ordens simuladas.")


def _terms(payload: out.PaperTermsIn) -> dict:
    return {field: getattr(payload, field) for field in out.PaperTermsIn.model_fields}


def _paper_row(holding: PaperHolding) -> out.PaperOut:
    paper, tax = holding.paper, holding.tax
    has_gain = holding.gain is not None and holding.invested
    return out.PaperOut(
        id=paper.id,
        code=paper.code,
        name=paper.name,
        kind=PaperKind(paper.kind),
        **_terms(paper),
        is_matured=holding.is_matured,
        quantity=holding.quantity,
        invested=holding.invested,
        value=holding.value,
        value_date=holding.value_date,
        basis=holding.basis,
        cost_reason=holding.cost_reason,
        observed_cdi_pct=holding.observed_cdi_pct,
        rate_source=holding.rate_source,
        inferred_rate=holding.inferred_rate,
        gain=holding.gain,
        gain_pct=round(float(holding.gain / holding.invested * 100), 2) if has_gain else None,
        tax=tax
        and out.RedemptionTaxOut(
            iof=tax.iof,
            income_tax=tax.income_tax,
            net_value=holding.value - tax.iof - tax.income_tax,
        ),
        reported_quantity=holding.reported_quantity,
    )


def _movement_row(movement: PaperMovement, paper: Paper) -> out.PaperMovementOut:
    return out.PaperMovementOut(
        id=movement.id,
        code=movement.code,
        name=paper.name,
        kind=movement.kind.value,
        movement_date=movement.movement_date,
        quantity=movement.quantity,
        amount=movement.amount,
        source=movement.source,
    )
