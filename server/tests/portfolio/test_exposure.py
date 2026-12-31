"""Who the money depends on, the limits of the FGC and when it may return. All invented."""

from datetime import date
from decimal import Decimal as D

import pytest

from app.market_data.models import AssetClass
from app.portfolio.exposure import Held, dependence, guarantee, issuer_key, schedule, top_sector
from app.portfolio.fixed_income import (
    FixedIncomeBook,
    MovementKind,
    Paper,
    PaperKind,
    PaperMovement,
)
from app.portfolio.off_exchange import Guarantee, OffExchangeClass, OffExchangePosition, ValueBasis

TODAY = date(2026, 12, 30)


def paper(kind, issuer="Banco Exemplo", value="1000", ends=None, code=None, applied=None):
    """A paper as the book tells it, so that only the book knows what each kind is."""
    code = code or f"{kind}-{issuer}-{ends}"
    terms = Paper(code=code, kind=PaperKind(kind), issuer=issuer, maturity_date=ends)
    entry = PaperMovement(
        code=code,
        kind=MovementKind.APPLICATION,
        movement_date=applied or date(2026, 1, 5),
        quantity=D(value),
        amount=D(value),
    )
    (position,) = FixedIncomeBook([terms], [entry]).positions(TODAY)
    return Held(
        name=position.name, asset_class=position.asset_class, value=position.value, paper=position
    )


def fund(name="Fundo Exemplo", value="500"):
    position = OffExchangePosition(
        key=name,
        asset_class=OffExchangeClass.FUND,
        name=name,
        invested=D(value),
        value=D(value),
        value_date=TODAY,
        basis=ValueBasis.REPORTED,
    )
    return Held(name=name, asset_class=OffExchangeClass.FUND, value=D(value), paper=position)


def share(symbol, value, owner=None, asset_class="stock", sector=None):
    return Held(
        name=symbol,
        asset_class=AssetClass(asset_class),
        value=D(value),
        owner=owner or symbol,
        owner_key=owner or symbol,
        sector=sector,
    )


def test_each_one_that_has_to_pay_appears_once():
    items, unknown, spread = dependence(
        [
            paper("cdb", "BANCO SERRANO S.A.", "1500"),
            paper("lig", "Banco Serrano", "800"),
            paper("lci", None, "700"),
            paper("treasury", None, "900", code="TESOURO SELIC 2029"),
            paper("cra", "Usina Exemplo", "100"),
            share("ITUB4", "1000", "Itaú Unibanco"),
            share("ITUB3", "600", "Itaú Unibanco"),
            share("KNCR11", "400", asset_class="fii"),
            share("BOVA11", "3000", asset_class="etf"),
            fund(),
        ]
    )
    assert [(row.name, row.kind, row.value, row.papers) for row in items] == [
        ("BANCO SERRANO S.A.", "bank", 2300, ["CDB", "LIG"]),
        ("Itaú Unibanco", "company", 1600, ["ITUB4", "ITUB3"]),
        ("Governo federal", "government", 900, ["Tesouro Selic 2029"]),
        ("KNCR11", "real_estate_fund", 400, ["KNCR11"]),
        ("Usina Exemplo", "company", 100, ["CRA"]),
    ]
    assert (unknown.value, unknown.papers) == (700, ["LCI"])
    assert (spread.value, [ref.name for ref in spread.papers]) == (
        3500,
        ["BOVA11", "Fundo Exemplo"],
    )


def test_a_bank_and_its_shares_stay_apart():
    items, _, _ = dependence([paper("cdb", "Banco Serrano"), share("SERR4", "10", "Banco Serrano")])
    assert len(items) == 2


@pytest.mark.parametrize(
    "name", ["Banco Itaú S.A.", "BANCO ITAU S/A", "Banco  Itaú SA", "banco itaú", "Banco Itaú, S.A"]
)
def test_the_same_bank_written_in_other_ways(name):
    assert issuer_key(name) == "banco itau"


def test_the_ending_is_only_taken_from_the_end():
    assert issuer_key("Banco da Casa") == "banco da casa"


def test_the_heaviest_sector_needs_five_assets():
    held = [share(f"AAA{i}", "100", sector="Bancos" if i < 2 else "Energia") for i in range(4)]
    assert top_sector(held) is None
    more = [*held, share("BBB1", "300", sector="Bancos"), paper("cdb")]
    assert top_sector(more) == ("Bancos", pytest.approx(500 / 700))


@pytest.mark.parametrize(
    ("kind", "covered_by"),
    [(kind, Guarantee.FGC) for kind in ("cdb", "rdb", "lc", "lci", "lca", "lcd")]
    + [(kind, Guarantee.NONE) for kind in ("lig", "lf", "cri", "cra", "debenture", "other")]
    + [("treasury", Guarantee.GOVERNMENT)],
)
def test_what_the_fgc_covers(kind, covered_by):
    assert list(guarantee([paper(kind)]).parts) == [covered_by]


@pytest.mark.parametrize(
    ("value", "near", "excess"),
    [
        ("200000", False, 0),
        ("200000.01", True, 0),
        ("249999.99", True, 0),
        ("250000", True, 0),
        ("250000.01", True, D("0.01")),
    ],
)
def test_the_limit_is_for_the_sum_in_each_bank(value, near, excess):
    half = D(value) - 100_000
    summary = guarantee(
        [
            paper("cdb", "Banco Serrano", str(half)),
            paper("lca", "BANCO SERRANO S.A.", "100000"),
            paper("lig", "Banco Serrano", "900000"),  # fora do FGC, não soma
            paper("cdb", "Banco Litoral", "1000"),
        ]
    )
    assert summary.banks_count == 2
    assert [(bank.value, bank.excess) for bank in summary.near_limit] == (
        [(D(value), excess)] if near else []
    )


def test_the_ceiling_of_everything_covered():
    banks = [paper("cdb", f"Banco {name}", "250000") for name in ("Um", "Dois", "Três", "Quatro")]
    assert not guarantee(banks).is_above_ceiling
    assert guarantee([*banks, paper("lci", None, "0.01")]).is_above_ceiling


def test_a_bank_that_is_not_known_is_told_and_not_summed():
    summary = guarantee([paper("cdb", None, "150000"), paper("lci", None, "150000")])
    assert (summary.banks_count, summary.near_limit) == (0, [])
    assert summary.has_unknown_bank and summary.has_value_at_cost
    assert guarantee([share("ITUB4", "10"), fund()]) is None


def test_when_each_part_may_return():
    held = [
        share("BOVA11", "1000", asset_class="etf"),
        paper("treasury", None, "10", date(2029, 3, 1), "TESOURO SELIC 2029"),
        paper("treasury", None, "20", date(2065, 12, 15), "TESOURO RENDA+ 2045", date(2026, 12, 1)),
        paper("treasury", None, "30", date(2065, 12, 15), "TESOURO EDUCA+ 2045", date(2026, 10, 1)),
        paper("cdb", "B", "200", date(2027, 8, 18)),
        paper("lci", "A", "100", date(2027, 1, 22)),
        paper("cdb", "C", "300", date(2026, 12, 29)),
        paper("cdb", "D", "400"),
        paper("cdb", "HOJE", "5", TODAY),
        fund(),
    ]
    lines = schedule(held, TODAY)
    assert [(line.when, line.year, line.value) for line in lines] == [
        ("now", None, 1040),
        ("overdue", None, 300),
        ("year", 2026, 5),
        ("year", 2027, 300),
        ("year", 2065, 20),
        ("fund_rules", None, 500),
        ("unknown", None, 400),
    ]
    assert sum(line.value for line in lines) == sum(item.value for item in held)
    assert [ref.name for ref in lines[3].papers] == ["LCI A", "CDB B"]


def test_more_than_four_years_are_joined_from_the_fourth_on():
    held = [paper("cdb", "A", "100", date(year, 5, 2)) for year in range(2027, 2031)]
    assert [line.when for line in schedule(held, TODAY)] == ["year"] * 4
    lines = schedule([*held, paper("cdb", "B", "7", date(2033, 1, 2))], TODAY)
    assert [(line.when, line.year, line.value) for line in lines[-2:]] == [
        ("year", 2029, 100),
        ("later", 2030, 107),
    ]
