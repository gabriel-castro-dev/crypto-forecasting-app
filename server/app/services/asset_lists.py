"""Simple lists of a market's last session: most traded, gainers and losers."""

from enum import StrEnum
from statistics import mode

from app.market_data.models import AssetClass

# Na moeda do mercado (R$ ou USDT). Abaixo disso, poucos negócios movem muito o preço.
MIN_FINANCIAL_VOLUME = 1_000_000


class AssetList(StrEnum):
    MOST_TRADED = "most_traded"
    GAINERS = "gainers"
    LOSERS = "losers"


def reference_session(rows: list[dict]) -> str:
    """Session most assets are at, even if a collection stopped halfway."""
    return mode(row["trade_date"] for row in rows)


def rank(rows: list[dict], kind: AssetList, asset_class: AssetClass | None = None) -> list[dict]:
    """Order the rows of ``asset_daily_summary`` for one list.

    Assets behind the market's session are left out: their change is not from today.
    """
    if not rows:
        return []
    session = reference_session(rows)
    current = [
        row
        for row in rows
        if row["trade_date"] >= session and asset_class in (None, row["asset_class"])
    ]
    if kind is AssetList.MOST_TRADED:
        return sorted(current, key=lambda row: row["financial_volume"] or 0, reverse=True)
    direction = 1 if kind is AssetList.GAINERS else -1
    moved = [
        row
        for row in current
        if (row["change_pct"] or 0) * direction > 0
        and (row["financial_volume"] or 0) > MIN_FINANCIAL_VOLUME
    ]
    return sorted(moved, key=lambda row: row["change_pct"] * direction, reverse=True)
