"""Payouts of one or many assets, with what depends on the day of the reading."""

from collections.abc import Collection
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.repositories.corporate_events_repository import CorporateEventsRepository

_BRASILIA = timezone(timedelta(hours=-3))
_YEAR = timedelta(days=365)


class PayoutsService:
    def __init__(self, events: CorporateEventsRepository):
        self._events = events

    def list_for(self, asset_ids: Collection[int]) -> dict[int, list[dict]]:
        """Payouts by asset id, newest record date first.

        Amounts are ``Decimal`` per share or quota, gross. ``status`` is ``paid`` from the
        payment date on and ``announced`` before it or while there is no date.
        """
        today = _today()
        payouts: dict[int, list[dict]] = {asset_id: [] for asset_id in asset_ids}
        for row in self._events.list_for(asset_ids):
            payment = row["payment_date"] and date.fromisoformat(row["payment_date"])
            payouts[row["asset_id"]].append(
                {
                    **row,
                    "amount": Decimal(row["amount"]),
                    "payment_date": payment,
                    "status": "paid" if payment and payment <= today else "announced",
                }
            )
        return payouts


def paid_last_12_months(payouts: list[dict]) -> Decimal:
    """Sum per share or quota of what was paid in the last twelve months."""
    start = _today() - _YEAR
    return sum(
        (p["amount"] for p in payouts if p["status"] == "paid" and p["payment_date"] > start),
        Decimal(0),
    )


def _today() -> date:
    return datetime.now(_BRASILIA).date()
