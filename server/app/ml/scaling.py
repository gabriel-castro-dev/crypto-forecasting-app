"""Pipeline do scikit-learn que escala as features antes do modelo."""

import numpy as np
from sklearn.compose import make_column_transformer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler


def with_scaling(model: object, clip_sigma: float) -> Pipeline:
    """Z-score cortado em ±clip_sigma em toda feature; ``symbol`` passa direto.

    Média e desvio saem só das linhas recebidas em ``fit``, então validação e
    origem da previsão nunca vazam para o treino.
    """
    clip = FunctionTransformer(
        np.clip,
        kw_args={"a_min": -clip_sigma, "a_max": clip_sigma},
        feature_names_out="one-to-one",
    )
    scaler = make_column_transformer(
        ("passthrough", ["symbol"]),
        remainder=make_pipeline(StandardScaler(), clip),
        verbose_feature_names_out=False,
    ).set_output(transform="pandas")
    return make_pipeline(scaler, model)
