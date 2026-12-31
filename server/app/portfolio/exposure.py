"""Who has to pay the person back, what the FGC guarantees and when the money may return."""

import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.market_data.models import AssetClass
from app.portfolio.b3_format import normalize
from app.portfolio.deposit_guarantee import CEILING, LIMIT, NEAR_LIMIT
from app.portfolio.off_exchange import (
    Debtor,
    Guarantee,
    OffExchangeClass,
    OffExchangePosition,
    ValueBasis,
)

_ZERO = Decimal(0)
_COMPANY_ENDING = re.compile(r"[\s,.-]*\b(s\s?[./]?\s?a|ltda)\.?$")
# Cada um já reúne muitos papéis: não é uma dependência só.
_SPREAD = {AssetClass.ETF, OffExchangeClass.FUND}
_GOVERNMENT = "Governo federal"
# Com setor de poucos papéis, a parte de cada um já diz tudo.
_MIN_FOR_SECTOR = 5
_MAX_YEARS = 4


@dataclass(frozen=True, slots=True, kw_only=True)
class Held:
    """One thing the person has, with a value.

    Attributes:
        name: As the person knows it: "ITUB4", "CDB Banco Exemplo".
        owner: Company or real estate fund behind an asset of the exchange.
        owner_key: Same for every asset of the same owner.
        paper: Set in fixed income and funds.
    """

    name: str
    asset_class: AssetClass | OffExchangeClass
    value: Decimal
    owner: str = ""
    owner_key: str = ""
    sector: str | None = None
    paper: OffExchangePosition | None = None


class DependenceKind(StrEnum):
    BANK = "bank"
    GOVERNMENT = "government"
    COMPANY = "company"
    REAL_ESTATE_FUND = "real_estate_fund"


@dataclass(frozen=True, slots=True)
class Dependence:
    """Everything that depends on one name. ``papers`` repeats a label for each paper."""

    name: str
    kind: DependenceKind
    asset_class: AssetClass | OffExchangeClass
    value: Decimal
    papers: list[str]


@dataclass(frozen=True, slots=True)
class PaperRef:
    """``label`` is the short name of the kind; ``ends_on``, the day it ends, if it does."""

    name: str
    label: str
    ends_on: date | None = None


@dataclass(frozen=True, slots=True)
class Part:
    value: Decimal
    papers: list[PaperRef]


@dataclass(frozen=True, slots=True)
class NearLimit:
    """A bank close to the limit. ``excess`` is what passes it, or zero."""

    name: str
    value: Decimal
    excess: Decimal
    has_value_at_cost: bool


@dataclass(frozen=True, slots=True)
class GuaranteeSummary:
    parts: dict[Guarantee, Part]
    banks_count: int
    near_limit: list[NearLimit]
    is_above_ceiling: bool
    has_unknown_bank: bool
    has_value_at_cost: bool


class When(StrEnum):
    NOW = "now"
    OVERDUE = "overdue"
    YEAR = "year"
    LATER = "later"
    FUND_RULES = "fund_rules"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ReturnLine:
    """``year`` is set in ``YEAR`` and, with the first of them, in ``LATER``."""

    when: When
    year: int | None
    value: Decimal
    papers: list[PaperRef]


def issuer_key(name: str) -> str:
    """The same bank written in different ways gives the same key."""
    return _COMPANY_ENDING.sub("", normalize(name))


def dependence(held: Iterable[Held]) -> tuple[list[Dependence], Dependence | None, Part]:
    """Who the money depends on, the largest first; papers without a known issuer; and what is
    already spread among many papers."""
    groups: dict[tuple, list[Held]] = defaultdict(list)
    unknown, spread = [], []
    for item in _by_value(held):
        paper = item.paper
        if item.asset_class in _SPREAD:
            spread.append(item)
        elif paper is None:
            kind = (
                DependenceKind.REAL_ESTATE_FUND
                if item.asset_class is AssetClass.FII
                else DependenceKind.COMPANY
            )
            groups[(kind, "exchange", item.owner_key)].append(item)
        elif paper.debtor is Debtor.GOVERNMENT:
            groups[(DependenceKind.GOVERNMENT, "paper", "")].append(item)
        elif paper.issuer is None:
            unknown.append(item)
        else:
            kind = DependenceKind(paper.debtor)
            groups[(kind, "paper", issuer_key(paper.issuer))].append(item)
    found = [_depends(kind, items) for (kind, *_), items in groups.items()]
    return (
        sorted(found, key=lambda row: (-row.value, row.name)),
        _depends(DependenceKind.BANK, unknown) if unknown else None,
        _part(spread),
    )


def top_sector(held: Iterable[Held]) -> tuple[str, float] | None:
    """Heaviest sector and its part of what is on the exchange, as a fraction."""
    exchange = [item for item in held if item.paper is None]
    if len(exchange) < _MIN_FOR_SECTOR:
        return None
    sectors: dict[str, Decimal] = defaultdict(Decimal)
    for item in exchange:
        if item.sector:
            sectors[item.sector] += item.value
    if not sectors:
        return None
    name = max(sectors, key=lambda sector: sectors[sector])
    return name, float(sectors[name] / sum(item.value for item in exchange))


def guarantee(held: Iterable[Held]) -> GuaranteeSummary | None:
    """What each guarantee covers; ``None`` without fixed income."""
    papers = [item for item in _by_value(held) if item.asset_class is OffExchangeClass.FIXED_INCOME]
    if not papers:
        return None
    by_guarantee = {
        kind: _part(items)
        for kind in Guarantee
        if (items := [item for item in papers if item.paper.guarantee is kind])
    }
    covered = [item for item in papers if item.paper.guarantee is Guarantee.FGC]
    banks: dict[str, list[Held]] = defaultdict(list)
    for item in covered:
        if item.paper.issuer:
            banks[issuer_key(item.paper.issuer)].append(item)
    near = []
    for items in banks.values():
        value = _total(items)
        if value > NEAR_LIMIT:
            excess = max(value - LIMIT, _ZERO)
            near.append(NearLimit(items[0].paper.issuer, value, excess, _has_cost(items)))
    return GuaranteeSummary(
        parts=by_guarantee,
        banks_count=len(banks),
        near_limit=sorted(near, key=lambda bank: -bank.value),
        is_above_ceiling=_total(covered) > CEILING,
        has_unknown_bank=any(item.paper.issuer is None for item in covered),
        has_value_at_cost=_has_cost(covered),
    )


def schedule(held: Iterable[Held], today: date) -> list[ReturnLine]:
    """When each part may come back, in the order of the screen. Adds up to everything."""
    lines: dict[tuple[When, int | None], list[Held]] = defaultdict(list)
    for item in _by_value(held):
        lines[_when(item, today)].append(item)
    years = sorted(year for when, year in lines if when is When.YEAR)
    if len(years) > _MAX_YEARS:
        first = years[_MAX_YEARS - 1]
        for year in years[_MAX_YEARS - 1 :]:
            lines[(When.LATER, first)] += lines.pop((When.YEAR, year))
    order = list(When)
    rows = []
    for (when, year), items in lines.items():
        part = _part(items)
        papers = part.papers
        if when in (When.YEAR, When.LATER, When.OVERDUE):
            papers = sorted(papers, key=lambda ref: (ref.ends_on, ref.name))
        rows.append(ReturnLine(when, year, part.value, papers))
    return sorted(rows, key=lambda row: (order.index(row.when), row.year or 0))


def _when(item: Held, today: date) -> tuple[When, int | None]:
    paper = item.paper
    if paper is None:
        return When.NOW, None
    if item.asset_class is OffExchangeClass.FUND:
        return When.FUND_RULES, None
    if paper.maturity and paper.maturity < today:
        return When.OVERDUE, None
    if paper.sellable_from and paper.sellable_from <= today:
        return When.NOW, None
    return (When.YEAR, paper.maturity.year) if paper.maturity else (When.UNKNOWN, None)


def _depends(kind: DependenceKind, items: Sequence[Held]) -> Dependence:
    first = items[0]
    if kind is DependenceKind.GOVERNMENT:
        name = _GOVERNMENT
    else:
        name = first.owner if first.paper is None else first.paper.issuer or ""
    papers = [item.paper.label if item.paper else item.name for item in items]
    return Dependence(name, kind, first.asset_class, _total(items), papers)


def _part(items: Sequence[Held]) -> Part:
    refs = [
        PaperRef(
            item.name,
            item.paper.label or item.name if item.paper else item.name,
            item.paper.maturity if item.paper else None,
        )
        for item in items
    ]
    return Part(_total(items), refs)


def _by_value(held: Iterable[Held]) -> list[Held]:
    return sorted(held, key=lambda item: (-item.value, item.name))


def _total(items: Iterable[Held]) -> Decimal:
    return sum((item.value for item in items), _ZERO)


def _has_cost(items: Iterable[Held]) -> bool:
    return any(item.paper.basis is ValueBasis.COST for item in items)
