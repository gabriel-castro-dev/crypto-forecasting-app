"""Reads and writes for the splits each asset had or will have."""

from collections import defaultdict
from collections.abc import Collection
from datetime import date
from decimal import Decimal

from app.market_data.models import AnnouncedSplit, SplitKind
from app.repositories.base import BaseRepository


class SplitsRepository(BaseRepository):
    _TABLE = "asset_splits"
    # Como texto, o numeric chega sem passar por ponto flutuante.
    _SELECT = "asset_id,ex_date,kind,ratio::text"

    def list_for(self, asset_ids: Collection[int]) -> dict[int, list[AnnouncedSplit]]:
        """Splits of the given assets, oldest first; assets without any are left out."""
        if not asset_ids:
            return {}
        return self._read(lambda query: query.in_("asset_id", list(asset_ids)))

    def replace(self, splits: dict[int, list[AnnouncedSplit]], source: str) -> int:
        """Make ``splits`` the only ones of the assets it names.

        Returns:
            Rows written; unchanged splits do not count.
        """
        stored = self._read(lambda query: query)
        writes, obsolete = [], []
        for asset_id, wanted in splits.items():
            current = {split.ex_date: split for split in stored.get(asset_id, [])}
            for split in wanted:
                known = current.pop(split.ex_date, None)
                if known is None or (known.kind, known.ratio) != (split.kind, split.ratio):
                    writes.append(
                        {
                            "asset_id": asset_id,
                            "ex_date": split.ex_date.isoformat(),
                            "kind": split.kind.value,
                            "ratio": str(split.ratio),
                            "source": source,
                        }
                    )
            obsolete += [(asset_id, ex_date) for ex_date in current]
        self._upsert_in_batches(self._TABLE, writes, on_conflict="asset_id,ex_date")
        for asset_id, ex_date in obsolete:
            self.supabase.table(self._TABLE).delete().eq("asset_id", asset_id).eq(
                "ex_date", ex_date.isoformat()
            ).execute()
        return len(writes)

    def _read(self, narrow) -> dict[int, list[AnnouncedSplit]]:
        rows = self._fetch_all(
            lambda: (
                narrow(self.supabase.table(self._TABLE).select(self._SELECT))
                .order("asset_id")
                .order("ex_date")
            )
        )
        found: dict[int, list[AnnouncedSplit]] = defaultdict(list)
        for row in rows:
            found[row["asset_id"]].append(
                AnnouncedSplit(
                    SplitKind(row["kind"]),
                    date.fromisoformat(row["ex_date"]),
                    Decimal(row["ratio"]),
                )
            )
        return dict(found)
