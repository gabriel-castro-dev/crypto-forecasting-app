"""News of an asset, what came out near a strong move and the highlights of a portfolio."""

from collections.abc import Collection
from datetime import date, datetime, time, timedelta, timezone

from app.market_data.calendar import closed_sessions, session_closes
from app.market_data.models import Benchmark, Market
from app.news.collect import RETENTION
from app.news.models import AssetKey, FilingType, NewsKind
from app.news.moves import Close, Move, strong_moves
from app.news.sources import all_sources, source_name, topic_rules
from app.news.topics import NewsTopic
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.daily_bars_repository import DailyBarsRepository
from app.repositories.news_repository import Cursor, NewsRepository
from app.schemas import news as out
from app.services.asset_catalog import AssetCatalog

_BITCOIN = "BTCUSDT"
_ONE_DAY = timedelta(days=1)
# 60 pregões cabem em 100 dias corridos, com folga para feriados.
_HISTORY_DAYS = timedelta(days=100)
_MAX_MOVE_ITEMS = 20


class NewsService:
    def __init__(
        self,
        news: NewsRepository,
        catalog: AssetCatalog,
        bars: DailyBarsRepository,
        benchmarks: BenchmarksRepository,
        now: datetime | None = None,
    ):
        self._news = news
        self._catalog = catalog
        self._bars = bars
        self._benchmarks = benchmarks
        self._now = now or datetime.now(timezone.utc)

    def for_asset(self, asset: dict, limit: int, before: Cursor | None) -> out.NewsPageOut:
        key = AssetKey(Market(asset["market"]), asset["symbol"])
        rows = self._news.list_for_asset(key, limit + 1, before)
        return self._page(key.market, rows, limit, with_filings=True)

    def headlines(
        self,
        market: Market,
        limit: int,
        before: Cursor | None,
        topics: Collection[NewsTopic] = (),
    ) -> out.NewsPageOut:
        rows = self._news.list_headlines(market, limit + 1, before, topics)
        return self._page(market, rows, limit, with_filings=False)

    def for_assets(
        self, assets: Collection[dict], limit: int, before: Cursor | None
    ) -> out.NewsPageOut:
        """Headlines and documents about held B3 assets."""
        symbols = {asset["symbol"] for asset in assets if asset["market"] == Market.B3}
        rows = self._news.list_for_symbols(Market.B3, symbols, limit + 1, before)
        return self._page(Market.B3, rows, limit, with_filings=True)

    def moves(self, asset: dict, limit: int) -> list[out.MoveOut]:
        """Strong moves while there are news to show for them, newest first."""
        market, symbol = Market(asset["market"]), asset["symbol"]
        start = self._first_day()
        closes = self._closes(asset, start)
        benchmark = self._benchmark(market, symbol, start)
        if not closes:
            return []
        latest = max([closes[-1].day, *(benchmark or [])])
        oldest = (self._now - RETENTION).date()
        found = [move for move in strong_moves(closes, benchmark) if move.previous_day >= oldest]
        return [
            out.MoveOut(
                session_date=move.day,
                return_pct=move.return_pct,
                benchmark=_BENCHMARK_NAMES[market] if benchmark is not None else None,
                benchmark_return_pct=move.benchmark_return_pct,
                is_latest_session=move.day == latest,
                items=[news_item(row) for row in self._items_of(move, market, symbol)],
            )
            for move in found[:limit]
        ]

    def highlights(self, assets: Collection[dict]) -> out.NewsHighlightsOut:
        """What is worth telling about held B3 assets.

        They are read together. Only a strong move, which is rare, costs one more query.
        """
        held = {asset["id"]: asset["symbol"] for asset in assets if asset["market"] == Market.B3}
        start = self._first_day()
        index = self._benchmark(Market.B3, "", start)
        # O pregão das telas é o último com preço, que chega na manhã seguinte.
        sessions = [day for day in closed_sessions(self._now) if not index or day <= max(index)]
        previous, last = sessions[-2:]
        rows = self._news.published_between(
            Market.B3, held.values(), _closing(Market.B3, previous), self._now
        )
        moves = []
        for asset_id, bars in self._bars.closes_by_asset(held.keys(), start).items():
            closes = [Close(day, close, adjusted) for day, close, adjusted in bars]
            newest = next(iter(strong_moves(closes, index)), None)
            if newest and newest.day == last:
                symbol = held[asset_id]
                count = len(self._items_of(newest, Market.B3, symbol))
                moves.append(
                    out.MoveHighlightOut(symbol=symbol, session_date=last, items_count=count)
                )
        return out.NewsHighlightsOut(
            moves=sorted(moves, key=lambda move: move.symbol),
            material_facts=[
                out.MaterialFactOut(
                    symbol=symbol,
                    published_at=row["published_at"],
                    time_known=row["time_known"],
                    news_id=row["id"],
                )
                for row in reversed(rows)
                if row["filing_type"] == FilingType.MATERIAL_FACT
                for symbol in sorted(row["symbols"])
            ],
        )

    def _page(
        self, market: Market, rows: list[dict], limit: int, with_filings: bool
    ) -> out.NewsPageOut:
        sources = [
            source
            for source in all_sources()
            if source.enabled
            and market in source.markets
            and (with_filings or source.kind == "rss")
        ]
        states = self._news.source_states()
        answered = [
            states[source.id].last_success_at
            for source in sources
            if source.id in states and states[source.id].last_success_at
        ]
        shown = rows[:limit]
        # O Valor e o Valor Investe publicam a mesma matéria com links diferentes.
        unique: dict[str | int, dict] = {}
        for row in shown:
            is_headline = row["kind"] == NewsKind.NEWS
            unique.setdefault(row["title"].casefold() if is_headline else row["id"], row)
        return out.NewsPageOut(
            items=[news_item(row) for row in unique.values()],
            updated_at=max(answered, default=None),
            sources=list(dict.fromkeys(source.name for source in sources)),
            next_before=write_cursor(shown[-1]) if len(rows) > limit else None,
        )

    def _first_day(self) -> date:
        return (self._now - RETENTION - _HISTORY_DAYS).date()

    def _closes(self, asset: dict, start: date) -> list[Close]:
        limit = (self._now.date() - start).days + 1
        rows = self._catalog.bars(asset, limit, start=start)
        return [
            Close(date.fromisoformat(row["trade_date"]), row["close"], row["adj_close"])
            for row in reversed(rows)
        ]

    def _benchmark(self, market: Market, symbol: str, start: date) -> dict[date, float] | None:
        """Ibovespa or Bitcoin by day; ``None`` for Bitcoin itself."""
        if market is Market.B3:
            rows = self._benchmarks.history(Benchmark.IBOV, start)
            return {date.fromisoformat(row["date"]): row["value"] for row in rows}
        if symbol == _BITCOIN:
            return None
        bitcoin = {"market": Market.CRYPTO, "symbol": _BITCOIN}
        return {close.day: close.price for close in self._closes(bitcoin, start)}

    def _items_of(self, move: Move, market: Market, symbol: str) -> list[dict]:
        """Texts of the window: material facts, notices, other documents, then headlines."""
        start, end = _window(move, market)
        rows = [
            row
            for row in self._news.published_between(market, [symbol], start, end)
            if _inside(row, start, end)
        ]
        # A leitura vem em ordem de data; a ordenação do Python mantém os empates.
        newest_first = reversed(rows)
        return sorted(newest_first, key=lambda row: _ORDER[row["filing_type"]])[:_MAX_MOVE_ITEMS]


_BENCHMARK_NAMES = {Market.B3: "IBOV", Market.CRYPTO: "BTC"}
_ORDER = {FilingType.MATERIAL_FACT: 0, FilingType.NOTICE: 1, FilingType.OTHER: 2, None: 3}


def _closing(market: Market, day: date) -> datetime:
    """When the session ends. A crypto day ends at the next midnight UTC."""
    if market is Market.B3:
        return session_closes()[day]
    return datetime.combine(day + _ONE_DAY, time.min, timezone.utc)


def _window(move: Move, market: Market) -> tuple[datetime, datetime]:
    """From one close to the next: what comes out later belongs to the next session."""
    return _closing(market, move.previous_day), _closing(market, move.day)


def _inside(row: dict, start: datetime, end: datetime) -> bool:
    """Whether the text certainly came out in the period.

    With only the day known, the whole day must fit: it could have come out after the close.
    """
    first = datetime.fromisoformat(row["published_at"])
    return start < first and (first if row["time_known"] else first + _ONE_DAY) <= end


def news_item(row: dict) -> out.NewsItemOut:
    """The answer for one stored row, with ``symbols`` when it was read with them."""
    label = topic_rules().labels.get(row.get("label"))
    return out.NewsItemOut.model_validate(
        row
        | {
            "source_name": source_name(row["source"]),
            "label": label and out.NewsLabelOut(id=label.id, name=label.name),
            "symbols": sorted(row.get("symbols", ())),
        }
    )


def write_cursor(row: dict) -> str:
    """``before`` of the next page: seconds since 1970 and the id, so ties are not lost."""
    return f"{int(datetime.fromisoformat(row['published_at']).timestamp())}-{row['id']}"


def read_cursor(text: str) -> Cursor:
    """Undo ``write_cursor``.

    Raises:
        ValueError: ``text`` did not come from a previous page.
    """
    seconds, _, item_id = text.partition("-")
    try:
        return Cursor(datetime.fromtimestamp(int(seconds), timezone.utc), int(item_id))
    except (OverflowError, OSError):
        raise ValueError(text) from None
