"""Who the money depends on, what is guaranteed, when it may return and how much it falls."""

from bisect import bisect_right
from collections.abc import Hashable
from datetime import date, timedelta
from decimal import Decimal

import pandas as pd

from app.market_data.models import Benchmark
from app.portfolio import risk
from app.portfolio.deposit_guarantee import CEILING, CHECKED_ON, LIMIT
from app.portfolio.exposure import (
    Dependence,
    Held,
    Part,
    dependence,
    guarantee,
    schedule,
    top_sector,
)
from app.portfolio.off_exchange import Guarantee, OffExchangeClass
from app.portfolio.performance import Prices, accumulate, period_return
from app.portfolio.wealth import to_cents
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.schemas import wealth as out
from app.services.wealth_reading import Item, WealthReading, money, ratio

# Folga para achar o último fechamento antes do começo.
_LOOKBACK = timedelta(days=15)
_FALL = -0.10


class WealthRisk:
    def __init__(self, benchmarks: BenchmarksRepository, today: date, sessions: list[date]):
        """
        Args:
            sessions: Closed sessions, oldest first.
        """
        self._benchmarks = benchmarks
        self._sessions = sessions
        self._today = today
        self.start = (pd.Timestamp(today) - pd.DateOffset(years=1)).date()

    def answer(self, portfolio_id: str, wealth: WealthReading) -> out.WealthRiskOut:
        held = [_held(wealth, item) for item in wealth.items]
        return out.WealthRiskOut(
            portfolio_id=portfolio_id,
            total=money(wealth.total),
            dependence=_dependence(held, wealth.total),
            guarantee=_guarantee(held),
            schedule=_schedule(held, wealth.total, self._today),
            market=self._market(wealth),
            unavailable_classes=wealth.unavailable,
        )

    def _market(self, wealth: WealthReading) -> out.MarketRiskOut:
        accumulated = self._accumulated(wealth)
        sessions = max(len(accumulated) - 1, 0)
        fall = None
        if sessions >= risk.MIN_SESSIONS:
            fall = risk.max_drawdown(list(accumulated), list(accumulated.values()))
        return out.MarketRiskOut(
            ibov_drop=self._ibov_drop(wealth),
            max_fall=fall
            and out.MaxFallOut(
                change=money(fall.change * wealth.total),
                change_pct=round(100 * fall.change, 2),
                start_date=fall.start,
                end_date=fall.end,
                to_recover_pct=round(100 * fall.to_recover, 2),
            ),
            sessions_missing=max(risk.MIN_SESSIONS - sessions, 0) if wealth.items else 0,
        )

    def _ibov_drop(self, wealth: WealthReading) -> out.IbovDropOut | None:
        """What today's holdings would lose, by how they moved with the index in a year."""
        values: dict[Hashable, float] = {}
        prices: dict[Hashable, Prices] = {}
        left_out = []
        funds = wealth.books.get(OffExchangeClass.FUND)
        quotas = funds.unit_prices(self.start - _LOOKBACK) if funds else {}
        for item in wealth.items:
            if item.asset_class is OffExchangeClass.FIXED_INCOME:
                continue
            # Preço ajustado: provento pago não é queda.
            series = (
                quotas.get(item.key, [])
                if item.asset_id is None
                else [(day, adjusted) for day, _, adjusted in wealth.exchange.bars[item.asset_id]]
            )
            if len(series) <= risk.MIN_SESSIONS:
                left_out.append(out.NamedOut(name=item.key_name, asset_class=item.asset_class))
                continue
            values[item.key], prices[item.key] = item.value, series
        if not values:
            return None
        rows = self._benchmarks.history(Benchmark.IBOV, self.start - _LOOKBACK)
        ibov = [(date.fromisoformat(row["date"]), float(row["value"])) for row in rows]
        beta = risk.beta(risk.daily_changes(values, prices), ibov)
        if beta is None:
            return None
        change = _FALL * beta * sum(values.values())
        return out.IbovDropOut(
            change=money(change), change_pct=ratio(change, wealth.total), left_out=left_out
        )

    def _accumulated(self, wealth: WealthReading) -> dict[date, float]:
        """Return of the whole portfolio, session by session, deposits discounted."""
        if not wealth.flows:
            return {}
        first = min(day for day, _ in wealth.flows)
        start = max(self.start, first - timedelta(days=1))
        # O ponto zero é o fechamento anterior.
        days = self._sessions[max(bisect_right(self._sessions, start) - 1, 0) :]
        books = [
            wealth.exchange.history.balances(days),
            *(book.history(days) for book in wealth.books.values()),
        ]
        income = [
            (entry.accrual_date, float(entry.known_amount)) for entry in wealth.exchange.income
        ]
        changes, before = [0.0], sum(float(book[0].value) for book in books)
        for i in range(1, len(days)):
            value = sum(float(book[i].value) for book in books)
            moved = sum(float(book[i].net_flow) for book in books)
            changes.append(
                period_return(
                    start=before,
                    end=value,
                    bought=max(moved, 0.0),
                    sold=max(-moved, 0.0),
                    income=sum(a for day, a in income if days[i - 1] < day <= days[i]),
                )
            )
            before = value
        return dict(zip(days, accumulate(changes)))


def _held(wealth: WealthReading, item: Item) -> Held:
    if item.asset_id is None:
        return Held(
            name=item.name,
            asset_class=item.asset_class,
            value=item.paper.value,
            paper=item.paper,
        )
    asset = wealth.exchange.assets[item.asset_id]
    return Held(
        name=item.key,
        asset_class=item.asset_class,
        value=Decimal(repr(round(item.value, 2))),
        owner=item.name,
        owner_key=asset.get("cnpj") or item.key,
        sector=asset.get("sector"),
    )


def _dependence(held: list[Held], total: float) -> out.DependenceOut:
    items, unknown, spread = dependence(held)
    sector = top_sector(held)
    return out.DependenceOut(
        items=[_depends(row, total) for row in items],
        unknown_issuer=unknown and _depends(unknown, total),
        spread=out.SpreadOut(
            value=money(spread.value),
            weight_pct=ratio(float(spread.value), total) or 0.0,
            names=[paper.name for paper in spread.papers],
        )
        if spread.papers
        else None,
        top_sector=sector
        and out.TopSectorOut(sector=sector[0], exchange_weight_pct=round(100 * sector[1], 2)),
    )


def _depends(row: Dependence, total: float) -> out.DependsOnOut:
    return out.DependsOnOut(
        name=row.name,
        kind=row.kind,
        asset_class=row.asset_class,
        value=money(row.value),
        weight_pct=ratio(float(row.value), total) or 0.0,
        papers=row.papers,
    )


def _guarantee(held: list[Held]) -> out.GuaranteeOut | None:
    summary = guarantee(held)
    if summary is None:
        return None

    def part(kind: Guarantee) -> out.PartOut | None:
        found: Part | None = summary.parts.get(kind)
        return found and out.PartOut(
            value=money(found.value),
            papers=[
                out.PaperRefOut(name=p.name, label=p.label, date=p.ends_on) for p in found.papers
            ],
        )

    return out.GuaranteeOut(
        limit=float(LIMIT),
        ceiling=float(CEILING),
        checked_on=CHECKED_ON,
        covered=part(Guarantee.FGC),
        government=part(Guarantee.GOVERNMENT),
        outside=part(Guarantee.NONE),
        banks_count=summary.banks_count,
        near_limit=[
            out.NearLimitOut(
                name=bank.name,
                value=money(bank.value),
                excess=money(bank.excess),
                has_value_at_cost=bank.has_value_at_cost,
            )
            for bank in summary.near_limit
        ],
        is_above_ceiling=summary.is_above_ceiling,
        has_unknown_bank=summary.has_unknown_bank,
        has_value_at_cost=summary.has_value_at_cost,
    )


def _schedule(held: list[Held], total: float, today: date) -> list[out.ReturnLineOut]:
    lines = schedule(held, today)
    cents = to_cents({i: float(line.value) for i, line in enumerate(lines)}, money(total))
    return [
        out.ReturnLineOut(
            when=line.when,
            year=line.year,
            value=cents[i],
            papers=[
                out.PaperRefOut(name=p.name, label=p.label, date=p.ends_on) for p in line.papers
            ],
        )
        for i, line in enumerate(lines)
    ]
