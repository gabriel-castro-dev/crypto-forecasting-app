"""Tax on a redemption of fixed income by a person, estimated from the general rules.

- Regressive table: Lei 11.033/2004, art. 1. https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm
- IOF of the first 29 days: Decreto 6.306/2007, art. 32 and annex.
- LCI, LCA, LIG, CRI and CRA: exempt when issued and paid up to 31/12/2026; 5% afterwards.
  Lei 15.588/2026, arts. 36 to 40. https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/l15588.htm
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

_ZERO = Decimal(0)
_CENT = Decimal("0.01")
_REGRESSIVE = {"cdb", "rdb", "lc", "lf", "treasury"}
_EXEMPT_UNTIL_2026 = {"lci", "lca", "lig", "cri", "cra"}
# Aplicadas direto no banco: a data da aplicação é a da emissão e do pagamento.
_BOUGHT_FROM_ISSUER = {"lci", "lca"}
_FIVE_PERCENT_FROM = date(2027, 1, 1)


@dataclass(frozen=True, slots=True)
class RedemptionTax:
    iof: Decimal
    income_tax: Decimal

    @classmethod
    def total(cls, parts: "Iterable[RedemptionTax]") -> "RedemptionTax":
        parts = list(parts)
        return cls(
            sum((p.iof for p in parts), _ZERO).quantize(_CENT),
            sum((p.income_tax for p in parts), _ZERO).quantize(_CENT),
        )


def estimate_tax(
    kind: str,
    applied_on: date | None,
    redeemed_on: date,
    gain: Decimal,
    issued_on: date | None = None,
) -> RedemptionTax | None:
    """Tax on ``gain``; ``None`` when the rule depends on something that is not known.

    Debentures are left out: the exempt ones look the same in the files of B3.
    """
    if kind == "lcd":
        return RedemptionTax(_ZERO, _ZERO)
    if applied_on is None:
        return None
    gain = max(gain, _ZERO)
    if kind in _REGRESSIVE:
        days = (redeemed_on - applied_on).days
        iof = gain * max(100 * (30 - days) // 30, 0) / 100
        return RedemptionTax(iof, (gain - iof) * _regressive_rate(days))
    if kind in _EXEMPT_UNTIL_2026:
        if applied_on < _FIVE_PERCENT_FROM:
            return RedemptionTax(_ZERO, _ZERO)
        issued_later = issued_on is not None and issued_on >= _FIVE_PERCENT_FROM
        if issued_later or (issued_on is None and kind in _BOUGHT_FROM_ISSUER):
            return RedemptionTax(_ZERO, gain * Decimal("0.05"))
    return None


def _regressive_rate(days: int) -> Decimal:
    if days <= 180:
        return Decimal("0.225")
    if days <= 360:
        return Decimal("0.20")
    if days <= 720:
        return Decimal("0.175")
    return Decimal("0.15")
