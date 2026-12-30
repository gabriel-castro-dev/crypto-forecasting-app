"""B3 public listing: registry data and payouts of any listed asset, ETF and BDR included."""

import json
from base64 import b64encode
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import httpx

from app.market_data.http import get_json
from app.market_data.models import (
    AssetClass,
    AssetProfile,
    CorporateEvent,
    EventType,
    MarketDataError,
)

_URL = "https://sistemaswebb3-listados.b3.com.br/listedCompaniesProxy/CompanyCall/"
_TYPES = {
    "DIVIDENDO": EventType.DIVIDEND,
    "JRS CAP PROPRIO": EventType.JCP,
    "RENDIMENTO": EventType.INCOME,
    "AMORTIZACAO RF": EventType.AMORTIZATION,
    "REST CAP DIN": EventType.CAPITAL_RETURN,
}
# "31/12/9999" é como a B3 escreve "data ainda não definida".
_UNDEFINED = date(9999, 12, 31)
_UNCLASSIFIED = "Não Classificados"


class B3Registry:
    source = "b3"

    def __init__(self, client: httpx.Client):
        self._client = client
        self._supplements: dict[str, dict] = {}

    def fetch_events(self, symbol: str) -> list[CorporateEvent]:
        try:
            events = [_event(row) for row in self._supplement(symbol).get("cashDividends") or []]
        except (KeyError, TypeError, ValueError, InvalidOperation):
            raise MarketDataError(f"Formato inesperado da B3 para {symbol}") from None
        return [event for event in events if event.amount > 0 and event.record_date != _UNDEFINED]

    def fetch_profile(self, symbol: str, asset_class: AssetClass) -> AssetProfile:
        """ISIN, sector and issuer CNPJ.

        Funds have no company record: only the ISIN is known, and only after a payout.
        """
        if asset_class in (AssetClass.FII, AssetClass.ETF):
            quotas = [e for e in self.fetch_events(symbol) if (e.isin or "")[6:9] == "CTF"]
            newest = max(quotas, key=lambda event: event.record_date, default=None)
            return AssetProfile(isin=newest.isin if newest else None)
        company = self._supplement(symbol).get("codeCVM")
        if not company:
            return AssetProfile()
        detail = self._call("GetDetail", {"codeCVM": company, "language": "pt-br"}) or {}
        try:
            isins = {row["code"]: row["isin"] for row in detail.get("otherCodes") or []}
            sector = (detail.get("industryClassification") or "").split(" / ")[0]
        except (AttributeError, KeyError, TypeError):
            raise MarketDataError(f"Formato inesperado da B3 para {symbol}") from None
        return AssetProfile(
            isin=isins.get(symbol),
            # A B3 troca vírgula por ponto: "Petróleo. Gás e Biocombustíveis".
            sector=None if sector in ("", _UNCLASSIFIED) else sector.replace(". ", ", "),
            cnpj=detail["cnpj"].zfill(14) if detail.get("cnpj") else None,
        )

    def _supplement(self, symbol: str) -> dict:
        """Record of the issuer, shared by all its share classes and read only once."""
        issuer = symbol[:4]
        if issuer not in self._supplements:
            found = self._call(
                "GetListedSupplementCompany", {"issuingCompany": issuer, "language": "pt-br"}
            )
            self._supplements[issuer] = found[0] if isinstance(found, list) and found else {}
        return self._supplements[issuer]

    def _call(self, name: str, query: dict) -> object:
        path = b64encode(json.dumps(query).encode()).decode()
        return get_json(self._client, f"{_URL}{name}/{path}")


def _event(row: dict) -> CorporateEvent:
    payment = _date(row["paymentDate"])
    return CorporateEvent(
        event_type=_TYPES.get(row["label"].strip(), EventType.UNSPECIFIED),
        amount=Decimal(row["rate"].replace(".", "").replace(",", ".")),
        record_date=_date(row["lastDatePrior"]),
        payment_date=None if payment == _UNDEFINED else payment,
        approved_on=_date(row["approvedOn"]),
        source=B3Registry.source,
        isin=row["isinCode"],
    )


def _date(text: str) -> date:
    return datetime.strptime(text, "%d/%m/%Y").date()
