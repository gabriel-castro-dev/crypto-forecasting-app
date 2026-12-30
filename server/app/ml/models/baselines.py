"""Baselines: o régua que qualquer candidato precisa bater para ser publicado.

Protocolo comum dos modelos do projeto, o do scikit-learn com DataFrames:

- ``fit(X, y)`` — só linhas de treino; ``X`` tem ``symbol`` e as features, ``y`` uma
  coluna por horizonte.
- ``predict(X) -> pd.DataFrame`` — colunas de ``y``, índice de ``X``.
"""

import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.linear_model import Ridge


class NaiveZeroReturn(BaseEstimator):
    """Random walk: o melhor palpite para o log-retorno futuro é zero."""

    def fit(self, X: pd.DataFrame, y: pd.DataFrame) -> "NaiveZeroReturn":
        self.target_columns_ = y.columns
        return self

    def predict(self, X: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame(0.0, index=X.index, columns=self.target_columns_)


class DriftBaseline(BaseEstimator):
    """Drift por símbolo: prevê o log-retorno médio observado no treino."""

    def fit(self, X: pd.DataFrame, y: pd.DataFrame) -> "DriftBaseline":
        self.symbol_means_ = y.groupby(X["symbol"]).mean()
        self.global_means_ = y.mean()
        return self

    def predict(self, X: pd.DataFrame) -> pd.DataFrame:
        # Símbolo fora do treino (histórico curto) cai na média global.
        means = self.symbol_means_.reindex(X["symbol"]).fillna(self.global_means_)
        return means.set_axis(X.index)


class RidgeBaseline(BaseEstimator):
    """Regressão linear regularizada sobre as features, todos os horizontes de uma vez."""

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha

    def fit(self, X: pd.DataFrame, y: pd.DataFrame) -> "RidgeBaseline":
        self.target_columns_ = y.columns
        self.ridge_ = Ridge(alpha=self.alpha).fit(X.drop(columns="symbol"), y)
        return self

    def predict(self, X: pd.DataFrame) -> pd.DataFrame:
        predictions = self.ridge_.predict(X.drop(columns="symbol"))
        return pd.DataFrame(predictions, index=X.index, columns=self.target_columns_)


def is_degenerate_prediction(predictions: pd.DataFrame, epsilon: float = 1e-12) -> bool:
    """True se o modelo colapsou no naive: variância ~zero em todos os horizontes.

    Sanity check em cima de candidatos "espertos": um modelo que produz isso está
    apenas imitando o random walk com custo maior.
    """
    return bool((predictions.std(ddof=0) <= epsilon).all())
