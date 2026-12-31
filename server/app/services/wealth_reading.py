"""Everything one real portfolio holds, read once for whichever screen asks."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date

from postgrest.exceptions import APIError

from app.portfolio.ledger import walk
from app.portfolio.models import TransactionKind
from app.portfolio.off_exchange import (
    OffExchangeBook,
    OffExchangeClass,
    OffExchangePosition,
    ValueBasis,
)
from app.portfolio.wealth import Flow
from app.repositories.errors import is_missing_table
from app.schemas import wealth as out
from app.services.portfolio_service import PortfolioError, PortfolioReading, PortfolioService

# Quem lê a renda fixa e os fundos de uma carteira, pelo id dela.
OffExchangeBooks = Mapping[OffExchangeClass, Callable[[str], OffExchangeBook]]

_INFORMED = {TransactionKind.INITIAL_POSITION, TransactionKind.ADJUSTMENT}


@dataclass(frozen=True, slots=True)
class Item:
    """One thing with a value, whatever its class. ``invested`` is ``None`` when unknown."""

    key: str
    name: str
    asset_class: out.WealthClass
    value: float
    invested: float | None
    value_date: date
    is_estimated: bool = False
    asset_id: int | None = None
    paper: OffExchangePosition | None = None

    @property
    def key_name(self) -> str:
        """The symbol, or the name of a paper or fund."""
        return self.key if self.paper is None else self.name


@dataclass(frozen=True, slots=True)
class WealthReading:
    """
    Attributes:
        books: Fixed income and funds; a class that could not be read is in ``unavailable``.
        items: Everything held that has a value.
        flows: Everything that entered (+) or left (-) since the beginning, in any order.
    """

    exchange: PortfolioReading
    books: dict[OffExchangeClass, OffExchangeBook]
    unavailable: list[OffExchangeClass]
    papers: list[OffExchangePosition]
    items: list[Item]
    flows: list[Flow]

    @property
    def total(self) -> float:
        return sum(item.value for item in self.items)

    @property
    def payouts(self) -> list[Flow]:
        """Payouts already paid, by the day they were."""
        return [
            (entry.payment_date, float(entry.known_amount))
            for entry in self.exchange.income
            if entry.status == "paid" and entry.payment_date
        ]

    def has_gross_payouts(self, start: date) -> bool:
        """Whether a payout after ``start`` has no known tax rule, and is before tax."""
        return any(
            entry.net_amount is None
            for entry in self.exchange.income
            if entry.status == "paid" and entry.payment_date and entry.payment_date > start
        )


class WealthReader:
    def __init__(self, portfolios: PortfolioService, books: OffExchangeBooks, today: date):
        self._portfolios = portfolios
        self._books = books
        self._today = today

    def read(self, portfolio_id: str, start: date | None) -> WealthReading:
        """Prices since a little before ``start``, or since the first transaction.

        Raises ``PortfolioError`` for a simulated portfolio: it is not wealth.
        """
        exchange = self._portfolios.reading(portfolio_id, start)
        if exchange.is_simulated:
            raise PortfolioError("O patrimônio só existe na carteira real.")
        books, papers, unavailable = {}, [], []
        flows: list[Flow] = exchange.history.flows()
        for off_class in OffExchangeClass:
            answer = self._read_book(off_class, portfolio_id)
            if answer is None:
                unavailable.append(off_class)
                continue
            books[off_class], held = answer
            papers += held
            flows += [(day, float(amount)) for day, amount in books[off_class].flows()]
        items = [*exchange_items(exchange), *map(_paper_item, papers)]
        return WealthReading(exchange, books, unavailable, papers, items, flows)

    def _read_book(
        self, off_class: OffExchangeClass, portfolio_id: str
    ) -> tuple[OffExchangeBook, list[OffExchangePosition]] | None:
        """``None`` while there is no reader of the class, or no table for it."""
        if off_class not in self._books:
            return None
        try:
            book = self._books[off_class](portfolio_id)
            return book, book.positions(self._today)
        except APIError as error:
            if not is_missing_table(error):
                raise
            return None


def exchange_items(reading: PortfolioReading) -> list[Item]:
    items = []
    for asset_id, position in reading.held.items():
        if asset_id not in reading.bars:
            continue
        day, close, _ = reading.bars[asset_id][-1]
        asset = reading.assets[asset_id]
        items.append(
            Item(
                key=asset["symbol"],
                name=asset["name"],
                asset_class=out.AssetClass(asset["asset_class"]),
                value=float(position.quantity) * close,
                invested=None if position.cost is None else float(position.cost),
                value_date=day,
                asset_id=asset_id,
            )
        )
    return items


def _paper_item(paper: OffExchangePosition) -> Item:
    return Item(
        key=paper.key,
        name=paper.name,
        asset_class=paper.asset_class,
        value=float(paper.value),
        invested=float(paper.invested),
        value_date=paper.value_date,
        is_estimated=paper.basis is not ValueBasis.REPORTED,
        paper=paper,
    )


def money(value) -> float | None:
    return None if value is None else round(float(value), 2)


def ratio(part: float | None, whole: float) -> float | None:
    return None if part is None or not whole else round(100 * part / whole, 2)


def informed_days(reading: PortfolioReading) -> list[date]:
    """Days on which units entered without a purchase, by the price of the day.

    By the ledger, which skips the Posição of B3 when the transactions already explain it.
    """
    return [
        step.transaction.trade_date
        for step in walk(reading.transactions)
        if step.transaction.kind in _INFORMED and step.transaction.asset_id in reading.bars
    ]


def without_history(reading: PortfolioReading, start: date) -> list[str]:
    """Assets without any price that were held or moved since ``start``."""
    moved = {
        t.asset_id for t in reading.transactions if not t.kind.is_cash and t.trade_date > start
    }
    return sorted(
        asset["symbol"]
        for asset_id, asset in reading.assets.items()
        if asset_id not in reading.bars and (asset_id in reading.held or asset_id in moved)
    )
