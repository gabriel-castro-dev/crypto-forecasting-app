"""brapi public listing: which assets trade on B3 and how much (no key needed)."""

import re

import httpx

from app.market_data.http import get_json
from app.market_data.models import AssetClass, ListedAsset, MarketDataError

_URL = "https://brapi.dev/api/quote/list"
_PAGE_SIZE = 300
_CLASSES = {
    "stock": AssetClass.STOCK,
    "unit": AssetClass.STOCK,
    "etf": AssetClass.ETF,
    "fii": AssetClass.FII,
    "bdr": AssetClass.BDR,
}
# Quatro caracteres e o número do tipo; exclui o fracionário (PETR4F).
_TICKER = re.compile(r"[A-Z0-9]{4}\d{1,2}")


class BrapiCatalog:
    def __init__(self, client: httpx.Client):
        self._client = client

    def list_assets(self) -> list[ListedAsset]:
        """First page of each listing type: far more than the universe needs."""
        assets: dict[str, ListedAsset] = {}
        for listing in ("stock", "fund", "bdr"):
            payload = get_json(
                self._client,
                _URL,
                {"type": listing, "sortBy": "volume", "sortOrder": "desc", "limit": _PAGE_SIZE},
            )
            try:
                rows = payload["stocks"]
                for row in rows:
                    asset_class = _CLASSES.get(row.get("subType"))
                    if asset_class is None or not _TICKER.fullmatch(row["stock"]):
                        continue
                    assets[row["stock"]] = ListedAsset(
                        symbol=row["stock"],
                        name=row.get("name") or row["stock"],
                        asset_class=asset_class,
                        traded_value=(row.get("close") or 0) * (row.get("volume") or 0),
                    )
            except (KeyError, TypeError):
                raise MarketDataError("Formato inesperado da lista da brapi") from None
        return sorted(assets.values(), key=lambda asset: asset.traded_value, reverse=True)
