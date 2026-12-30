"""Rules to join payouts announced by more than one source.

The exchange is the reference: it carries the type, follows amendments and cancellations,
and covers every kind of asset. Notices from CVM and FNET arrive days earlier, so they hold
the place of a payout until the exchange lists it.
"""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal

from app.market_data.models import AnnouncedSplit, CorporateEvent

# A B3 mostra 12 meses; a folga evita tratar como cancelado o que só saiu da janela.
_OFFICIAL_PERIOD = timedelta(days=330)
_CONFIRMATION_DEADLINE = timedelta(days=10)
_AMOUNT_PRECISION = Decimal("1e-12")

# Final do código de negociação para cada tipo de papel no ISIN (posições 7 a 11).
_SUFFIXES = {"ACNOR": "3", "ACNPR": "4", "ACNPA": "5", "ACNPB": "6"}
_UNIT_SUFFIX = "11"  # units (UNT ou CDA) e cotas de fundo (CTF)


class AssetLinker:
    """Finds which asset an event belongs to: by ISIN, by symbol, then by the ISIN's meaning."""

    def __init__(self, assets: list[dict]):
        self._by_isin = {asset["isin"]: asset["id"] for asset in assets if asset["isin"]}
        self._by_symbol = {asset["symbol"]: asset["id"] for asset in assets}

    def find(self, event: CorporateEvent | AnnouncedSplit) -> int | None:
        for key, index in (
            (event.isin, self._by_isin),
            (event.symbol, self._by_symbol),
            (symbol_from_isin(event.isin or ""), self._by_symbol),
        ):
            if key in index:
                return index[key]
        return None


def symbol_from_isin(isin: str) -> str | None:
    """Trading symbol implied by the ISIN of a common share, preferred share, unit or quota.

    ``None`` for anything else (rights, receipts, debentures, BDRs), whose symbol the ISIN
    does not tell.
    """
    issuer, kind = isin[2:6], isin[6:11]
    if kind[:3] in ("UNT", "CDA", "CTF"):
        return issuer + _UNIT_SUFFIX
    return issuer + _SUFFIXES[kind] if kind in _SUFFIXES else None


def merge(
    official: list[CorporateEvent] | None,
    notices: list[CorporateEvent],
    stored_official: list[CorporateEvent],
    today: date,
) -> list[CorporateEvent]:
    """Payouts of one asset, without repeating what two sources announced.

    Args:
        official: What the exchange lists now; ``None`` when it did not answer.
        notices: Payouts from notices in force.
        stored_official: What the exchange listed in previous runs. It replaces a missing
            answer and keeps payouts older than the period the exchange still shows.
    """
    oldest = today - _OFFICIAL_PERIOD
    # Lista que tinha proventos recentes e volta vazia é falha da B3, não cancelamento geral.
    if not official and any(e.record_date >= oldest for e in stored_official):
        official = None
    if official is None:
        reference = stored_official
    else:
        reference = official + [e for e in stored_official if e.record_date < oldest]
        # Passado o prazo, aviso que a B3 não listou foi cancelado ou corrigido.
        deadline = today - _CONFIRMATION_DEADLINE
        notices = [n for n in notices if not oldest <= n.record_date < deadline]
    pending = [notice for notice in notices if not _is_listed(notice, reference)]
    unique = {
        (e.event_type, e.record_date, e.payment_date, e.amount): e
        for e in map(_rounded, reference + pending)
    }
    return list(unique.values())


def _is_listed(notice: CorporateEvent, reference: list[CorporateEvent]) -> bool:
    """Tell whether the exchange already lists the decision behind a notice.

    Amounts are not compared: when they differ, one side is waiting for an amendment.
    """
    return any(
        event.record_date == notice.record_date
        and (notice.approved_on is None or event.approved_on == notice.approved_on)
        for event in reference
    )


def _rounded(event: CorporateEvent) -> CorporateEvent:
    return replace(event, amount=event.amount.quantize(_AMOUNT_PRECISION))
