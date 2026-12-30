"""Splits found by comparing stored prices with the ones that just arrived."""

from datetime import date
from decimal import Decimal as D
from unittest.mock import MagicMock

import pytest

from app.ingestion.b3_daily import ingest_bars
from app.market_data.models import DailyBar, Split
from app.market_data.splits import find_split

DAYS = [date(2026, 12, day) for day in (21, 22, 23, 28)]


def bars(*closes, days=DAYS):
    return [DailyBar(day, c, c, c, c, c, 100) for day, c in zip(days, closes)]


def stored(*closes):
    return {day: (close, close) for day, close in zip(DAYS, closes)}


@pytest.mark.parametrize(
    ("before", "after", "ratio"),
    [
        ((40.0, 41.0, 42.0), (20.0, 20.5, 21.0, 21.3), D(2)),
        ((4.0, 4.1, 4.2), (40.0, 41.0, 42.0, 42.5), D("0.1")),
        # Bonificação de 10%, com o preço que a fonte arredonda.
        ((38.42, 38.5, 39.01), (34.927273, 35.0, 35.463638, 35.6), D("1.1")),
    ],
)
def test_ratio_and_first_session_in_the_new_scale(before, after, ratio):
    assert find_split(stored(*before), bars(*after)) == Split(date(2026, 12, 28), ratio)


def test_scale_changed_before_the_next_session():
    split = find_split(stored(40.0, 41.0, 42.0), bars(20.0, 20.5, 21.0))
    assert split == Split(date(2026, 12, 28), D(2))


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ((40.0, 41.0, 42.0), (40.0, 41.0, 42.0, 21.0)),  # queda de verdade
        ((40.0, 41.0, 42.0), (40.1, 41.1, 42.1, 42.0)),  # correção pequena
        ((40.0, 41.0, 42.0), (40.0, 41.0, 21.0, 21.0)),  # correção de um dia só
        ((40.0, 41.0), (20.0, 20.5)),  # pouca história para ter certeza
    ],
)
def test_what_is_not_a_split(before, after):
    assert find_split(stored(*before), bars(*after)) is None


def test_payout_does_not_look_like_a_split():
    before = {day: (40.0, 40.0) for day in DAYS[:3]}
    after = [DailyBar(day, 40, 40, 40, 40, 38, 100) for day in DAYS]
    assert find_split(before, after) is None


def test_collection_reports_the_split_as_text():
    provider, assets, prices = MagicMock(), MagicMock(), MagicMock()
    provider.fetch_bars.return_value = bars(20.0, 20.5, 21.0, 21.3)
    assets.list_active.return_value = [{"id": 7, "symbol": "BBAS3"}]
    prices.closes_since.return_value = {7: stored(40.0, 41.0, 42.0)}
    prices.upsert.return_value = 4
    from datetime import datetime, timezone

    now = datetime(2026, 12, 29, 10, tzinfo=timezone.utc)
    report = ingest_bars(provider, assets, prices, now, pause=0)
    assert report.splits == [{"asset_id": 7, "ex_date": "2026-12-28", "ratio": "2"}]
