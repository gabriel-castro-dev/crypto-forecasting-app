"""FNET (B3/CVM): payout notices of real estate funds, one XML form each."""

import logging
import time
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

import httpx
from defusedxml import DefusedXmlException
from defusedxml.ElementTree import ParseError, fromstring

from app.market_data.http import get_bytes, get_json
from app.market_data.models import CorporateEvent, EventType, MarketDataError, Notice, NoticeBatch

logger = logging.getLogger(__name__)

_URL = "https://fnet.bmfbovespa.com.br/fnet/publico/"
_PAYOUTS = {"idCategoriaDocumento": 14, "idTipoDocumento": 41}
_PAGE_SIZE = 100
_ACTIVE = "A"
_OVERLAP = timedelta(days=3)
# A retificação cria outro documento e inativa o antigo, que segue na lista com a data
# original: é preciso olhar para trás para descobrir.
_WITHDRAWAL_PERIOD = timedelta(days=45)
_MAX_DOCUMENT_BYTES = 2 * 1024 * 1024
_TYPES = {"Rendimento": EventType.INCOME, "Amortizacao": EventType.AMORTIZATION}


class FnetPayoutNotices:
    source = "fnet"

    def __init__(self, client: httpx.Client, pause: float = 0.2):
        self._client = client
        self._pause = pause

    def fetch_notices(self, since: date) -> NoticeBatch:
        batch = NoticeBatch()
        since -= _OVERLAP
        for ref, delivered, status in self._list(min(since, date.today() - _WITHDRAWAL_PERIOD)):
            if status != _ACTIVE:
                batch.withdrawn.add(ref)
            elif delivered >= since:
                try:
                    content = get_bytes(
                        self._client,
                        _URL + "downloadDocumento",
                        {"id": ref},
                        max_bytes=_MAX_DOCUMENT_BYTES,
                    )
                    batch.notices.append(parse_notice(ref, content))
                except MarketDataError as error:
                    logger.warning("Aviso %s do FNET ilegível: %s", ref, error)
                    batch.failed.append(ref)
                time.sleep(self._pause)
        return batch

    def _list(self, since: date) -> list[tuple[str, date, str]]:
        """``(id, delivery date, status)`` of every notice, whatever its status."""
        found: dict[str, tuple[str, date, str]] = {}
        offset = 0
        while True:
            page = get_json(
                self._client,
                _URL + "pesquisarGerenciadorDocumentosDados",
                {"d": 1, "s": offset, "l": _PAGE_SIZE, "o[0][dataEntrega]": "desc", **_PAYOUTS},
            )
            try:
                rows = [
                    (str(row["id"]), _delivered(row["dataEntrega"]), row["situacaoDocumento"])
                    for row in page["data"]
                ]
            except (KeyError, TypeError, ValueError):
                raise MarketDataError("Formato inesperado da lista do FNET") from None
            found |= {row[0]: row for row in rows}
            if len(rows) < _PAGE_SIZE or rows[-1][1] < since:
                return list(found.values())
            offset += _PAGE_SIZE
            time.sleep(self._pause)


def parse_notice(ref: str, content: bytes) -> Notice:
    try:
        root = fromstring(content, forbid_dtd=True)
        events = [
            _event(ref, payout, payout.find(kind))
            for payout in root.iter("Provento")
            for kind in _TYPES
            if payout.find(kind) is not None
        ]
    except (ParseError, DefusedXmlException):
        raise MarketDataError("XML inválido") from None
    except (InvalidOperation, ValueError):
        raise MarketDataError("Campo inválido no aviso") from None
    return Notice(ref, tuple(event for event in events if event.amount > 0))


def _event(ref: str, payout, form) -> CorporateEvent:
    def field(parent, name: str) -> str:
        return (parent.findtext(name) or "").strip()

    payment = field(form, "DataPagamento")
    return CorporateEvent(
        event_type=_TYPES[form.tag],
        amount=Decimal(field(form, "ValorProvento")),
        record_date=date.fromisoformat(field(form, "DataBase")),
        payment_date=date.fromisoformat(payment) if payment else None,
        source=FnetPayoutNotices.source,
        source_ref=ref,
        isin=field(payout, "CodISIN") or None,
        symbol=field(payout, "CodNegociacao") or None,
    )


def _delivered(text: str) -> date:
    return datetime.strptime(text[:10], "%d/%m/%Y").date()
