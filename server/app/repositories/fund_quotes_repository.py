"""Registry and daily quotas of investment funds: public data from CVM."""

from collections import defaultdict
from collections.abc import Collection, Iterable
from datetime import date
from decimal import Decimal

from app.market_data.fund_names import search_key
from app.market_data.models import FundQuote, ListedFund
from app.portfolio.funds import QuotaSeries
from app.repositories.base import BaseRepository

_FUND_COLUMNS = "cnpj,name,search_key,fund_class,tax_rule"
_MAX_MATCHES = 60


class FundQuotesRepository(BaseRepository):
    _FUNDS = "investment_funds"
    _QUOTES = "fund_quotes"

    def find(self, cnpjs: Collection[str]) -> list[dict]:
        """Registry rows of the given CNPJs."""
        if not cnpjs:
            return []
        query = self.supabase.table(self._FUNDS).select(_FUND_COLUMNS)
        return query.in_("cnpj", sorted(cnpjs)).execute().data

    def search(self, name: str) -> list[dict]:
        """Funds that may be called ``name``, for ``match_fund`` to choose from."""
        words = search_key(name).split()
        if not words:
            return []
        query = self.supabase.table(self._FUNDS).select(_FUND_COLUMNS)
        exact = query.eq("search_key", " ".join(words)).limit(_MAX_MATCHES).execute().data
        # Depois, as que têm o começo de todas as palavras; por fim, só da mais longa.
        for group in (words, [max(words, key=len)]):
            query = self.supabase.table(self._FUNDS).select(_FUND_COLUMNS)
            for word in group:
                query = query.ilike("search_key", f"%{word[:5]}%")
            found = query.order("cnpj").limit(_MAX_MATCHES).execute().data
            if found:
                known = {row["cnpj"] for row in exact}
                return exact + [row for row in found if row["cnpj"] not in known]
        return exact

    def quotes(self, cnpjs: Collection[str], start: date) -> dict[str, list[QuotaSeries]]:
        """Quotas since ``start``, one series for each subclass."""
        if not cnpjs:
            return {}
        rows = self._fetch_all(
            lambda: (
                self.supabase.table(self._QUOTES)
                .select("cnpj,subclass,quote_date,quota::text")
                .in_("cnpj", sorted(cnpjs))
                .gte("quote_date", start.isoformat())
                .order("cnpj")
                .order("subclass")
                .order("quote_date")
            )
        )
        series: dict[tuple[str, str], QuotaSeries] = defaultdict(lambda: QuotaSeries([], []))
        for row in rows:
            found = series[row["cnpj"], row["subclass"]]
            found.days.append(date.fromisoformat(row["quote_date"]))
            found.quotas.append(Decimal(row["quota"]))
        by_fund: dict[str, list[QuotaSeries]] = defaultdict(list)
        for (cnpj, _), found in series.items():
            by_fund[cnpj].append(found)
        return dict(by_fund)

    # Usados só pelo job.

    def sync_registry(self, funds: Iterable[ListedFund]) -> int:
        """Store the registry; unchanged funds are not written.

        Returns:
            Rows written.
        """
        stored = {
            row["cnpj"]: row
            for row in self._fetch_all(
                lambda: self.supabase.table(self._FUNDS).select(_FUND_COLUMNS).order("cnpj")
            )
        }
        rows = [
            {
                "cnpj": fund.cnpj,
                "name": fund.name,
                "search_key": search_key(fund.name),
                "fund_class": fund.fund_class,
                "tax_rule": fund.tax_rule,
            }
            for fund in funds
        ]
        changed = [row for row in rows if stored.get(row["cnpj"]) != row]
        self._upsert_in_batches(self._FUNDS, changed, on_conflict="cnpj")
        return len(changed)

    def held(self) -> dict[str, date]:
        """Funds someone has, with the first day that matters."""
        rows = self.supabase.rpc("held_funds", {}).execute().data
        return {row["cnpj"]: date.fromisoformat(row["first_day"]) for row in rows}

    def quotes_since(self, cnpjs: Collection[str]) -> dict[str, date | None]:
        """First month already collected for each fund."""
        if not cnpjs:
            return {}
        query = self.supabase.table(self._FUNDS).select("cnpj,quotes_since")
        rows = query.in_("cnpj", sorted(cnpjs)).execute().data
        return {
            row["cnpj"]: row["quotes_since"] and date.fromisoformat(row["quotes_since"])
            for row in rows
        }

    def set_quotes_since(self, cnpjs: Collection[str], month: date) -> None:
        query = self.supabase.table(self._FUNDS).update({"quotes_since": month.isoformat()})
        query.in_("cnpj", sorted(cnpjs)).execute()

    def upsert_quotes(self, quotes: list[FundQuote]) -> int:
        rows = [
            {
                "cnpj": quote.cnpj,
                "subclass": quote.subclass,
                "quote_date": quote.day.isoformat(),
                "quota": str(quote.quota),
            }
            for quote in quotes
        ]
        self._upsert_in_batches(self._QUOTES, rows, on_conflict="cnpj,subclass,quote_date")
        return len(rows)
