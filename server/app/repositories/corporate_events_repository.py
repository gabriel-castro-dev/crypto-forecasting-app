"""Reads and writes for the cash payouts of each asset."""

from collections import defaultdict
from collections.abc import Collection
from dataclasses import fields
from datetime import date
from decimal import Decimal

from app.market_data.models import CorporateEvent, EventType, Market
from app.repositories.base import BaseRepository

_DATES = ("record_date", "ex_date", "payment_date", "approved_on")
# O que identifica um provento no banco, além do ativo.
_KEY = ("event_type", "record_date", "payment_date", "amount")
# isin e symbol só servem para achar o ativo.
_COLUMNS = [f.name for f in fields(CorporateEvent) if f.name not in ("isin", "symbol")]

# Como texto, o numeric chega sem passar por ponto flutuante.
_SELECT = "id,asset_id," + ",".join(
    "amount::text" if name == "amount" else name for name in _COLUMNS
)


class CorporateEventsRepository(BaseRepository):
    _TABLE = "corporate_events"
    _DELETE_BATCH_SIZE = 200

    def by_asset(self) -> dict[int, dict[int, CorporateEvent]]:
        """``{asset_id: {row id: event}}`` for every stored payout."""
        rows = self._fetch_all(lambda: self.supabase.table(self._TABLE).select(_SELECT).order("id"))
        stored: dict[int, dict[int, CorporateEvent]] = defaultdict(dict)
        for row in rows:
            stored[row["asset_id"]][row["id"]] = _from_row(row)
        return dict(stored)

    def replace(
        self,
        stored: dict[int, dict[int, CorporateEvent]],
        events: dict[int, list[CorporateEvent]],
    ) -> tuple[int, int]:
        """Make ``events`` the only payouts of the assets it names.

        Writes before deleting: a failure halfway leaves a repeated payout, which the
        next run fixes, instead of a missing one.

        Args:
            stored: What ``by_asset`` returned.
            events: Wanted payouts by asset, without repetition.

        Returns:
            Rows written and rows deleted; unchanged payouts count in neither.
        """
        writes, obsolete = [], []
        for asset_id, wanted in events.items():
            current = {_key(event): (row, event) for row, event in stored.get(asset_id, {}).items()}
            wanted_by_key = {_key(event): event for event in wanted}
            for key, event in wanted_by_key.items():
                if key not in current or _to_row(current[key][1]) != _to_row(event):
                    writes.append({"asset_id": asset_id, **_to_row(event)})
            obsolete += [row for key, (row, _) in current.items() if key not in wanted_by_key]
        self._upsert_in_batches(
            self._TABLE, writes, on_conflict="asset_id,event_type,record_date,payment_date,amount"
        )
        for start in range(0, len(obsolete), self._DELETE_BATCH_SIZE):
            self.supabase.table(self._TABLE).delete().in_(
                "id", obsolete[start : start + self._DELETE_BATCH_SIZE]
            ).execute()
        return len(writes), len(obsolete)

    def list_for(self, asset_ids: Collection[int]) -> list[dict]:
        """Every payout of the given assets, newest record date first."""
        if not asset_ids:
            return []
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select(_SELECT)
                .in_("asset_id", list(asset_ids))
                .order("record_date", desc=True)
                .order("payment_date", desc=True)
                .order("id")
            )
        )

    def list_upcoming(self, market: Market, today: date, oldest_undated: date) -> list[dict]:
        """Payouts of the followed assets of ``market`` still to be paid, with their ``asset``.

        Without a payment date, only the ones whose record date is ``oldest_undated`` or later.
        """
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select(f"{_SELECT},created_at,asset:assets!inner(symbol,name,asset_class)")
                .eq("asset.market", market)
                .eq("asset.is_active", True)
                .or_(
                    f"payment_date.gt.{today},"
                    f"and(payment_date.is.null,record_date.gte.{oldest_undated})"
                )
                .order("id")
            )
        )


def _key(event: CorporateEvent) -> tuple:
    return tuple(getattr(event, name) for name in _KEY)


def _to_row(event: CorporateEvent) -> dict:
    row = {name: getattr(event, name) for name in _COLUMNS}
    row |= {name: row[name] and row[name].isoformat() for name in _DATES}
    return row | {"amount": str(event.amount)}


def _from_row(row: dict) -> CorporateEvent:
    values = {name: row[name] for name in _COLUMNS}
    values |= {name: row[name] and date.fromisoformat(row[name]) for name in _DATES}
    return CorporateEvent(
        **values | {"amount": Decimal(row["amount"]), "event_type": EventType(row["event_type"])}
    )
