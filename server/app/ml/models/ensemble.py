"""Ensemble por média simples de modelos já ajustados (regra do ADR-0004)."""

import pandas as pd
from sklearn.base import BaseEstimator


def mean_predictions(predictions: list[pd.DataFrame]) -> pd.DataFrame:
    """Média elemento a elemento de previsões alinhadas (mesmo índice/colunas)."""
    if not predictions:
        raise ValueError("mean_predictions exige ao menos uma previsão.")
    stacked = sum(predictions[1:], start=predictions[0].copy())
    return stacked / len(predictions)


class MeanEnsemble(BaseEstimator):
    """Média das previsões dos membros; segue o protocolo fit/predict do projeto."""

    def __init__(self, members: list):
        if len(members) < 2:
            raise ValueError("MeanEnsemble exige ao menos dois membros.")
        self.members = members

    def fit(self, X: pd.DataFrame, y: pd.DataFrame) -> "MeanEnsemble":
        self.fitted_members_ = [member.fit(X, y) for member in self.members]
        return self

    def predict(self, X: pd.DataFrame) -> pd.DataFrame:
        return mean_predictions([member.predict(X) for member in self.fitted_members_])
