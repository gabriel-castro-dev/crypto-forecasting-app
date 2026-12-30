"""How the ranges of several assets become one, and how often that range is right."""

from datetime import date, timedelta

import numpy as np
import pytest

from app.portfolio.projection import Range, combine, correlations, grown


def prices(changes):
    start = date(2026, 1, 1)
    levels = 10 * np.exp(np.cumsum(changes))
    return [(start + timedelta(days=i), float(p)) for i, p in enumerate(levels)]


def test_one_asset_keeps_its_own_range():
    alone = Range(900, 1000, 1200)
    assert combine({1: alone}, {1: []}) == alone
    assert combine({}, {}) == Range(0, 0, 0)


def test_without_enough_history_everything_falls_together():
    ranges = {1: Range(900, 1000, 1100), 2: Range(1800, 2000, 2300)}
    whole = combine(ranges, {1: prices(np.full(30, 0.01))})
    assert (whole.lower, whole.middle, whole.upper) == pytest.approx((2700, 3000, 3400))


def test_diversification_narrows_the_range_but_never_as_much_as_independence():
    rng = np.random.default_rng(3)
    series = {i: prices(rng.normal(0, 0.01, 250)) for i in (1, 2)}
    ranges = {i: Range(900, 1000, 1100) for i in (1, 2)}
    whole = combine(ranges, series)
    # Independentes: raiz de 2 × 100 = 141. Juntos: 200. Um quarto do caminho: perto de 158.
    assert 1836 < whole.lower < 1846
    assert 2154 < whole.upper < 2164


def test_opposite_moves_are_not_a_promise_of_protection():
    rng = np.random.default_rng(3)
    changes = rng.normal(0, 0.01, 250)
    assert correlations([prices(changes), prices(-changes)])[0, 1] == 0.25


def test_a_rate_is_yearly_in_sessions():
    assert grown(1000, 0.12, 252) == pytest.approx(1120)
    assert grown(1000, 0.12, 0) == 1000


def test_the_range_holds_about_8_in_10_results():
    """Oito ativos com fator comum e caudas grossas; faixa de cada um tirada só do passado.

    A soma dos mínimos acerta mais de 90%, que é prometer menos do que se sabe; tratar como
    independentes acerta perto de 60%.
    """
    rng = np.random.default_rng(11)
    trials, horizon, assets = 250, 21, 8
    hits = 0
    for _ in range(trials):
        scale = rng.uniform(0.008, 0.025, assets)
        load = np.clip(rng.normal(0.55, 0.12, assets), 0, 0.95)

        def draw(sessions):
            market = rng.standard_t(5, (sessions, 1)) / np.sqrt(5 / 3)
            own = rng.standard_t(5, (sessions, assets)) / np.sqrt(5 / 3)
            return scale * (load * market + np.sqrt(1 - load**2) * own)

        past, future = draw(756), draw(horizon).sum(axis=0)
        level = np.vstack([np.zeros(assets), past.cumsum(axis=0)])
        bands = np.exp(np.quantile(level[horizon:] - level[:-horizon], [0.1, 0.5, 0.9], axis=0))
        value = 1000 * rng.dirichlet(np.ones(assets))
        whole = combine(
            {i: Range(*(value[i] * bands[:, i])) for i in range(assets)},
            {i: prices(past[-250:, i]) for i in range(assets)},
        )
        hits += whole.lower <= value @ np.exp(future) <= whole.upper
    assert 0.75 <= hits / trials <= 0.90
