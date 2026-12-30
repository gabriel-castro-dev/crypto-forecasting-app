"""Trading sessions of each market."""

from datetime import date, datetime

from app.market_data.models import Market
from app.repositories.base import BaseRepository


class MarketSessionsRepository(BaseRepository):
    _TABLE = "market_sessions"

    def sync(self, market: Market, closes: dict[date, datetime]) -> int:
        """Make the stored sessions equal to ``closes``; return how many changed."""
        rows = self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select("session_date,closes_at")
                .eq("market", market)
                .order("session_date")
            )
        )
        stored = {
            date.fromisoformat(row["session_date"]): datetime.fromisoformat(row["closes_at"])
            for row in rows
        }
        changed = [
            {"market": market, "session_date": day.isoformat(), "closes_at": close.isoformat()}
            for day, close in closes.items()
            if stored.get(day) != close
        ]
        self._upsert_in_batches(self._TABLE, changed, on_conflict="market,session_date")
        # Feriado decretado depois: o pregão que estava previsto deixa de existir.
        cancelled = [day.isoformat() for day in stored if day not in closes]
        if cancelled:
            self.supabase.table(self._TABLE).delete().eq("market", market).in_(
                "session_date", cancelled
            ).execute()
        return len(changed) + len(cancelled)

    def closed_since(self, market: Market, start: date, now: datetime) -> list[dict]:
        """Sessions from ``start`` that had already closed by ``now``, oldest first."""
        return (
            self.supabase.table(self._TABLE)
            .select("session_date,closes_at")
            .eq("market", market)
            .gte("session_date", start.isoformat())
            .lte("closes_at", now.isoformat())
            .order("session_date")
            .limit(self._READ_PAGE_SIZE)
            .execute()
        ).data
