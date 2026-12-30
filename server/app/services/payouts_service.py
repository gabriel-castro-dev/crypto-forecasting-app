"""Payouts of one or many assets, with what depends on the day of the reading."""

from collections.abc import Collection
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from math import prod

from app.market_data.models import AnnouncedSplit, Market
from app.repositories.corporate_events_repository import CorporateEventsRepository
from app.services.payout_tax import net_amount, payout_kind

_BRASILIA = timezone(timedelta(hours=-3))
_YEAR = timedelta(days=365)
# Empresa que aprova sem marcar o pagamento costuma marcar dentro do ano.
_UNDATED_FOR = timedelta(days=365)


class PayoutsService:
    def __init__(self, events: CorporateEventsRepository):
        self._events = events

    def list_for(self, assets: Collection[dict]) -> dict[int, list[dict]]:
        """Payouts by asset id, newest record date first.

        ``assets`` need ``id`` and ``asset_class``. Amounts are ``Decimal`` per share or
        quota. ``status`` is ``paid`` from the payment date on, and ``announced`` before it
        or while there is no date.
        """
        today = _today()
        classes = {asset["id"]: asset["asset_class"] for asset in assets}
        payouts: dict[int, list[dict]] = {asset_id: [] for asset_id in classes}
        for row in self._events.list_for(classes):
            payouts[row["asset_id"]].append(_describe(row, classes[row["asset_id"]], today))
        return payouts

    def upcoming(self) -> list[dict]:
        """Payouts of every followed B3 asset still to be paid, newest announcement first.

        The fields of ``list_for`` plus ``asset_id``, ``symbol``, ``name``, ``asset_class`` and
        ``announced_on``. Funds do not tell when they decided: theirs is the day we learned of
        it, or the record date when it is earlier.
        """
        today = _today()
        found = []
        for row in self._events.list_upcoming(Market.B3, today, today - _UNDATED_FOR):
            payout = _describe(row, row["asset"]["asset_class"], today)
            learned_on = datetime.fromisoformat(row["created_at"]).astimezone(_BRASILIA).date()
            announced_on = payout["approved_on"] or min(payout["record_date"], learned_on)
            found.append(
                payout | row["asset"] | {"asset_id": row["asset_id"], "announced_on": announced_on}
            )
        return sorted(found, key=lambda p: (-p["announced_on"].toordinal(), p["symbol"]))


def paid_last_12_months(
    payouts: list[dict], splits: Collection[AnnouncedSplit] = (), day: date | None = None
) -> Decimal:
    """Gross sum per share or quota of what was paid in the last twelve months.

    What was declared before a split is converted to the units of ``day`` (today, by
    default), so that the sum can be divided by the price of that day.
    """
    today = _today()
    start, day = today - _YEAR, day or today

    def units_since(record_date: date) -> Decimal:
        ratios = (split.ratio for split in splits if record_date < split.ex_date <= day)
        return prod(ratios, start=Decimal(1))

    return sum(
        (
            payout["gross_per_unit"] / units_since(payout["record_date"])
            for payout in payouts
            if payout["status"] == "paid" and payout["payment_date"] > start
        ),
        Decimal(0),
    )


def _describe(row: dict, asset_class: str, today: date) -> dict:
    gross = Decimal(row["amount"])
    payment = date.fromisoformat(row["payment_date"]) if row["payment_date"] else None
    kind = payout_kind(row["event_type"], asset_class)
    net, tax_status = net_amount(gross, kind, asset_class, payment or today)
    return {
        "kind": kind,
        "status": "paid" if payment and payment <= today else "announced",
        "gross_per_unit": gross,
        "net_per_unit": net,
        "tax_status": tax_status,
        "record_date": date.fromisoformat(row["record_date"]),
        "ex_date": row["ex_date"],
        "payment_date": payment,
        "approved_on": date.fromisoformat(row["approved_on"]) if row.get("approved_on") else None,
        "source": row["source"],
    }


def _today() -> date:
    return datetime.now(_BRASILIA).date()
