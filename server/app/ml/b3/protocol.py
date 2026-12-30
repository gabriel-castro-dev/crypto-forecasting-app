"""Rules of one research cycle, fixed before any candidate is trained.

Reasons and sources: ``docs/ml/2026-12-30-pesquisa-previsao-b3.md``. Changing a
value here starts a new cycle, which needs a new final period.
"""

HORIZONS = (5, 21, 63)  # sessões
QUANTILES = (0.1, 0.5, 0.9)

# Histórico mínimo para um ativo treinar ou receber previsão.
MIN_HISTORY = 252

# Baselines. Desde B3-2 (experiments.md), a faixa é centrada em zero.
EWMA_DECAY = {5: 0.94, 21: 0.97, 63: 0.97}
QUANTILE_WINDOW = 756

# Divisão do tempo, em sessões. O embargo cobre o maior horizonte.
EMBARGO = 63
FOLD_SESSIONS = 252
N_FOLDS = 6
FINAL_SESSIONS = 252
# Parte final do treino usada só para corrigir a cobertura dos modelos quantílicos.
CALIBRATION_SHARE = 0.25

# Gate.
MIN_GAIN = 0.02
MIN_RANK_CORRELATION = 0.02
SIGNIFICANCE = 0.05
COVERAGE_BOUNDS = (0.75, 0.85)

SEED = 42
# Fixo: o resultado do boosting depende do número de threads.
THREADS = 4
