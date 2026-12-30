"""Walk-forward comparison of candidates and the publication gate."""

from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy.stats import t as student_t
from sklearn.model_selection import TimeSeriesSplit

from app.ml.b3.models import Model
from app.ml.b3.protocol import (
    COVERAGE_BOUNDS,
    EMBARGO,
    FINAL_SESSIONS,
    FOLD_SESSIONS,
    N_FOLDS,
    SIGNIFICANCE,
)
from app.ml.b3.targets import (
    SessionScores,
    Target,
    baseline,
    compare,
    coverage,
    minimum_gain,
)

Split = tuple[pd.DataFrame, pd.DataFrame]


@dataclass(frozen=True)
class Report:
    """How one candidate did against the baseline."""

    target: str
    horizon: int
    model: str
    gain: float
    fold_gains: tuple[float, ...]
    p_value: float
    sessions: int
    coverage: float | None = None
    baseline_coverage: float | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def split_periods(dataset: pd.DataFrame, target: Target, horizon: int) -> tuple[Split, list[Split]]:
    """Separate the final period, opened once, from the development folds.

    The cut is the same for every horizon: the last ``FINAL_SESSIONS`` sessions
    whose longest target is already known.

    Returns:
        ``(train, final)`` and the list of ``(train, evaluation)`` folds.
    """
    known = dataset[dataset[target.column(horizon)].notna()]
    final_end = int(dataset["session"].max()) - EMBARGO
    final_start = final_end - FINAL_SESSIONS + 1
    session = known["session"]
    final = known[session.between(final_start, final_end)]
    development = known[session < final_start - EMBARGO]
    return (development, final), list(_folds(development))


def _folds(development: pd.DataFrame) -> Iterator[Split]:
    first, last = development["session"].min(), development["session"].max()
    sessions = np.arange(first, last + 1)
    # Divide pregões, não linhas: um pregão fica inteiro de um lado só.
    splitter = TimeSeriesSplit(n_splits=N_FOLDS, test_size=FOLD_SESSIONS, gap=EMBARGO)
    for train, evaluation in splitter.split(sessions):
        yield (
            development[development["session"].between(first, sessions[train[-1]])],
            development[
                development["session"].between(sessions[evaluation[0]], sessions[evaluation[-1]])
            ],
        )


def evaluate(
    target: Target, horizon: int, name: str, build: Callable[[], Model], splits: list[Split]
) -> Report:
    """Train on the past of each split and score on what comes next."""
    scores: list[SessionScores] = []
    evaluated, predictions = [], []
    for train, evaluation in splits:
        predicted = build().fit(train, horizon).predict(evaluation)
        scores.append(compare(target, evaluation, horizon, predicted))
        evaluated.append(evaluation)
        predictions.append(predicted)
    lengths = [len(score.advantage) for score in scores]
    pooled = SessionScores(
        pd.concat([score.advantage for score in scores]),
        float(np.average([score.reference for score in scores], weights=lengths)),
    )
    covered = baseline_covered = None
    if target is Target.RANGE:
        frame = pd.concat(evaluated)
        covered = coverage(frame, horizon, np.concatenate(predictions))
        baseline_covered = coverage(frame, horizon, baseline(target, frame, horizon))
    return Report(
        target=target,
        horizon=horizon,
        model=name,
        gain=pooled.gain,
        fold_gains=tuple(score.gain for score in scores),
        p_value=better_than_zero(pooled.advantage.to_numpy()),
        sessions=sum(lengths),
        coverage=covered,
        baseline_coverage=baseline_covered,
    )


def better_than_zero(advantage: np.ndarray) -> float:
    """One-sided Diebold-Mariano p-value for serially correlated observations.

    Long-run variance from the first ``m = T^(1/3)`` periodogram ordinates and a
    Student t with ``2m`` degrees of freedom (Coroneo and Iacone, 2020).
    """
    size = len(advantage)
    ordinates = int(size ** (1 / 3))
    centered = advantage - advantage.mean()
    spectrum = np.abs(np.fft.rfft(centered)[1 : ordinates + 1]) ** 2
    standard_error = np.sqrt(spectrum.mean() / size / size)
    if standard_error == 0:
        return 1.0
    return float(student_t.sf(advantage.mean() / standard_error, 2 * ordinates))


def failures(report: Report, tests: int = 1) -> list[str]:
    """Reasons why a report does not pass the gate; empty when it passes.

    Args:
        report: Development folds or final period.
        tests: Candidates tried for the same target and horizon (Bonferroni).
            Zero skips the significance test, which a single year cannot support.
    """
    reasons = []
    if report.gain < minimum_gain(Target(report.target)):
        reasons.append(f"ganho {report.gain:+.3f} abaixo da margem")
    if min(report.fold_gains) <= 0:
        reasons.append("ganho não positivo em algum fold")
    if tests and report.p_value >= SIGNIFICANCE / tests:
        reasons.append(f"p = {report.p_value:.3f}, sem significância")
    low, high = COVERAGE_BOUNDS
    if report.coverage is not None and not low <= report.coverage <= high:
        reasons.append(f"cobertura {report.coverage:.1%} fora de {low:.0%} a {high:.0%}")
    return reasons
