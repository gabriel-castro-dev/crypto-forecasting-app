"""B3 public listing: registry data, payouts and splits of any listed asset, ETF and BDR included."""

import json
from base64 import b64encode
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import httpx

from app.market_data.calendar import next_session
from app.market_data.http import get_json
from app.market_data.models import (
    AnnouncedSplit,
    AssetClass,
    AssetProfile,
    CorporateEvent,
    EventType,
    MarketDataError,
    SplitKind,
)

_URL = "https://sistemaswebb3-listados.b3.com.br/listedCompaniesProxy/CompanyCall/"
_TYPES = {
    "DIVIDENDO": EventType.DIVIDEND,
    "JRS CAP PROPRIO": EventType.JCP,
    "RENDIMENTO": EventType.INCOME,
    "AMORTIZACAO RF": EventType.AMORTIZATION,
    "REST CAP DIN": EventType.CAPITAL_RETURN,
}
_SPLITS = {
    "DESDOBRAMENTO": SplitKind.SPLIT,
    "GRUPAMENTO": SplitKind.REVERSE_SPLIT,
    "BONIFICACAO": SplitKind.BONUS,
}
_RATIO_PRECISION = Decimal("1e-12")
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

    def fetch_splits(self, symbol: str) -> list[AnnouncedSplit]:
        found: dict[tuple[str, date], AnnouncedSplit] = {}
        try:
            for row in self._supplement(symbol).get("stockDividends") or []:
                split = _split(row)
                if split is None:
                    continue
                # Grupar e desdobrar no mesmo dia, para eliminar frações, é uma mudança só.
                key = (split.isin, split.ex_date)
                found[key] = _combined(found[key], split) if key in found else split
        except (KeyError, TypeError, ValueError, InvalidOperation):
            raise MarketDataError(f"Formato inesperado da B3 para {symbol}") from None
        return [split for split in found.values() if split.ratio != 1]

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
        amount=_number(row["rate"]),
        record_date=_date(row["lastDatePrior"]),
        payment_date=None if payment == _UNDEFINED else payment,
        approved_on=_date(row["approvedOn"]),
        source=B3Registry.source,
        isin=row["isinCode"],
    )


def _split(row: dict) -> AnnouncedSplit | None:
    """``None`` for what does not change how many units of the asset each person has."""
    kind = _SPLITS.get(row["label"].strip())
    ex_date = kind and next_session(_date(row["lastDatePrior"]))
    # Bonificação em outra classe de ação não muda a quantidade desta.
    if ex_date is None or (kind is SplitKind.BONUS and row["assetIssued"] != row["isinCode"]):
        return None
    factor = _number(row["factor"])
    if factor <= 0:
        raise ValueError("factor")
    # No grupamento, o fator é o que cada unidade vira; nos outros, o percentual a mais.
    ratio = factor if kind is SplitKind.REVERSE_SPLIT else 1 + factor / 100
    return AnnouncedSplit(kind, ex_date, ratio.quantize(_RATIO_PRECISION), row["isinCode"])


def _combined(first: AnnouncedSplit, second: AnnouncedSplit) -> AnnouncedSplit:
    ratio = (first.ratio * second.ratio).quantize(_RATIO_PRECISION)
    if first.kind is not second.kind:
        kind = SplitKind.SPLIT if ratio > 1 else SplitKind.REVERSE_SPLIT
    else:
        kind = first.kind
    return replace(first, kind=kind, ratio=ratio)


def _number(text: str) -> Decimal:
    return Decimal(text.replace(".", "").replace(",", "."))


def _date(text: str) -> date:
    return datetime.strptime(text, "%d/%m/%Y").date()
