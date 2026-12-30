"""Income tax withheld from a payout, for a person living in Brazil.

Rules and sources in docs/design/Design.md, section 8 (Proventos). Only what can be told
per share is modelled: the 10% on dividends above R$ 50 thousand a month from the same
company depends on the position, so it belongs to the portfolio.
"""

from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.market_data.models import AssetClass, EventType

# (início, alíquota), da mais recente para a mais antiga. Vale a data do pagamento.
# LC 224/2025, arts. 8º e 14; Lei 9.249/1995, art. 9º, § 2º. Conferir a cada janeiro.
_JCP_RATES = (
    (date(2026, 1, 1), Decimal("0.175")),
    (date.min, Decimal("0.15")),
)


class PayoutKind(StrEnum):
    """Kind as the screens name it."""

    DIVIDEND = "dividend"
    JCP = "jcp"
    FII_INCOME = "fii_income"
    OTHER = "other"


class TaxStatus(StrEnum):
    EXEMPT = "exempt"
    ESTIMATED = "estimated"
    UNKNOWN = "unknown"


def payout_kind(event_type: EventType, asset_class: AssetClass) -> PayoutKind:
    if event_type == EventType.DIVIDEND:
        return PayoutKind.DIVIDEND
    if event_type == EventType.JCP:
        return PayoutKind.JCP
    if event_type == EventType.INCOME and asset_class == AssetClass.FII:
        return PayoutKind.FII_INCOME
    return PayoutKind.OTHER


def net_amount(
    gross: Decimal, kind: PayoutKind, asset_class: AssetClass, paid_on: date
) -> tuple[Decimal | None, TaxStatus]:
    """Amount after tax and how sure we are; no amount when there is no rule for it."""
    if asset_class == AssetClass.BDR or kind == PayoutKind.OTHER:
        return None, TaxStatus.UNKNOWN
    if kind == PayoutKind.JCP:
        rate = next(rate for start, rate in _JCP_RATES if paid_on >= start)
        return gross * (1 - rate), TaxStatus.ESTIMATED
    return gross, TaxStatus.EXEMPT
