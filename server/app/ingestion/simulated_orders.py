"""Executes simulated orders and pays simulated portfolios, right after prices are stored."""

import logging
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Protocol

from postgrest.exceptions import APIError

from app.market_data.models import Market, Split
from app.orders.models import SessionBar
from app.orders.simulation import SimulatedBook, settle, traded_bars
from app.portfolio.ledger import positions_at
from app.repositories.assets_repository import AssetsRepository
from app.repositories.errors import is_missing_table
from app.repositories.simulations_repository import SimulationsRepository

logger = logging.getLogger(__name__)

# (id do ativo, símbolo, início) -> barras, da mais antiga para a mais nova, com trade_date,
# open, high e low.
BarsReader = Callable[[int, str, date], list[dict]]


class PayoutSource(Protocol):
    def list_for(self, assets: Collection[dict]) -> dict[int, list[dict]]: ...


@dataclass
class SettlementReport:
    portfolios: int = 0
    stored: int = 0
    failed: int = 0


def settle_simulations(
    market: Market,
    simulations: SimulationsRepository,
    assets_repo: AssetsRepository,
    read_bars: BarsReader,
    now: datetime,
    splits: Mapping[int, Sequence[Split]] | None = None,
    payouts_source: PayoutSource | None = None,
) -> SettlementReport:
    """Bring every simulated portfolio of a market up to the prices already stored.

    A portfolio with an asset that could not be read is left for the next run, whole:
    deciding part of it could spend money or units twice. Repeating a run is safe.
    """
    books = [b for b in simulations.books(market) if b.orders or b.transactions]
    held = {
        asset_id
        for book in books
        for asset_id, position in positions_at(book.transactions).items()
        if position.quantity
    }
    splits = splits or {}
    waiting = {order.asset_id for book in books for order in book.orders}
    assets = {row["id"]: row for row in assets_repo.find_by_ids(held | waiting)}
    # Quem vendeu tudo ainda recebe o provento a que tinha direito.
    owned = {t.asset_id for book in books for t in book.transactions}
    payouts = _read_payouts(payouts_source, assets_repo.find_by_ids(owned))

    bars: dict[int, list[SessionBar]] = {}
    unreadable = set()
    for asset_id, asset in assets.items():
        starts = [
            order.confirmed_at.astimezone(timezone.utc).date() - timedelta(days=1)
            for book in books
            for order in book.orders
            if order.asset_id == asset_id
        ]
        try:
            starts += [split.ex_date for split in splits.get(asset_id, [])]
            if starts:
                rows = read_bars(asset_id, asset["symbol"], min(starts))
                bars[asset_id] = traded_bars(market, rows, splits.get(asset_id, []), now)
        except Exception as error:
            logger.warning("%s ficou sem execução: %s", asset["symbol"], type(error).__name__)
            unreadable.add(asset_id)

    report = SettlementReport()
    for book in books:
        report.portfolios += 1
        if unreadable & _asset_ids(book):
            report.failed += 1
            continue
        try:
            for action in settle(market, book, bars, splits, payouts, now):
                report.stored += simulations.apply(book.portfolio_id, action)
        except Exception as error:
            # Sem a mensagem: ela poderia trazer valores da carteira.
            logger.error("Uma carteira simulada falhou: %s", type(error).__name__)
            report.failed += 1
    logger.info(
        "Simulação %s: %s carteiras, %s registros, %s com falha.",
        market,
        report.portfolios,
        report.stored,
        report.failed,
    )
    return report


def _read_payouts(source: PayoutSource | None, assets: list[dict]) -> dict[int, list[dict]]:
    if source is None or not assets:
        return {}
    try:
        return source.list_for(assets)
    except APIError as error:
        # Provento atrasado entra na próxima vez; ordem não espera por ele.
        if not is_missing_table(error):
            raise
        logger.warning("Simulação sem proventos: %s.", error.code)
        return {}


def _asset_ids(book: SimulatedBook) -> set[int]:
    held = {i for i, position in positions_at(book.transactions).items() if position.quantity}
    return held | {order.asset_id for order in book.orders}
