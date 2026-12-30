"""Stretches of price history that must not teach nor judge a model.

Only the ML module ignores them; the stored bars stay as the source sent them.
Large moves that really happened (March 2020, 26/10/2026, HAPV3) are kept.
Each case is explained in ``docs/ml/experiments.md``.
"""

import pandas as pd

# Primeira data confiável de cada ativo.
_TRUSTED_SINCE = {
    "NATU3": "2025-07-02",  # série anterior parada, com volume zero
    "UGPA3": "2021-06-28",  # idem
    "XPML11": "2026-01-19",  # preço dividido por 100 e ajuste incoerente antes disso
    "RAIZ55": "2026-11-09",  # grupamento sem ajuste: 0,33 vira 24,40 em duas etapas
    "JBSS32": "2025-06-09",  # antes era JBSS3; dobrou de preço na troca pelo BDR
}
# (símbolo, primeiro dia errado, último dia errado)
_WRONG_DAYS = (("RECR11", "2025-11-03", "2025-11-06"),)  # cai e volta 29%, sem notícia
_FII_ADJUSTED_SINCE = "2022-01-01"


def without_unreliable(bars: pd.DataFrame) -> pd.DataFrame:
    """Drop known errors and sessions in which the asset did not trade.

    A bar with zero volume repeats an old price. Taken as real, it would teach
    that the asset does not move.
    """
    day, symbol = bars["trade_date"], bars["symbol"]
    keep = bars["volume"] > 0
    keep &= ~((bars["asset_class"] == "fii") & (day < _FII_ADJUSTED_SINCE))
    for name, since in _TRUSTED_SINCE.items():
        keep &= ~((symbol == name) & (day < since))
    for name, first, last in _WRONG_DAYS:
        keep &= ~((symbol == name) & day.between(first, last))
    return bars[keep]
