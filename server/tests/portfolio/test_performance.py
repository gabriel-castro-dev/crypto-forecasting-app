"""Time-weighted return, checked by hand."""

from datetime import date

import pytest
from test_ledger import entry

from app.portfolio.models import TransactionSource
from app.portfolio.performance import (
    PortfolioHistory,
    accumulate,
    cdi_accumulated,
    index_accumulated,
)
from app.portfolio.risk import beta, daily_changes, max_drawdown, typical_move


def d(day):
    return date(2026, 1, day)


def total_return(history, sessions):
    return accumulate(day.change for day in history.results(sessions))[-1]


def test_deposit_sale_and_payout_by_hand():
    """Conta feita à mão.

    Dia   Fechamento  O que aconteceu               Valor    Conta do dia
    05/01     10,00   compra 100 a 10,00 (1.000)    1.000    1.000 / 1.000        = 1,0000
    06/01     11,00                                 1.100    1.100 / 1.000        = 1,1000
    07/01     12,00   aporte: compra 100 a 11,00    2.400    2.400 / (1.100+1.100) = 1,090909
    08/01     11,40   provento de 0,60 por ação     2.280    (2.280 + 120) / 2.400 = 1,0000
    09/01     12,00   vende 50 a 12,00 (600)        1.800    (1.800 + 600) / 2.280 = 1,052632

    1,1 × 1,090909 × 1,052632 = 1,2 × 1,052632 = 1,263158, ou seja, 26,32%.
    Sem separar o aporte, 2.520 recebidos ou em carteira sobre 2.100 aplicados dariam 20%.
    """
    history = PortfolioHistory(
        [
            entry("buy", 5, "100", "10"),
            entry("buy", 7, "100", "11"),
            entry("sell", 9, "50", "12"),
        ],
        {1: [(d(2), 9.8), (d(5), 10), (d(6), 11), (d(7), 12), (d(8), 11.4), (d(9), 12)]},
        income=[(d(8), 120.0)],
    )
    results = history.results([d(2), d(5), d(6), d(7), d(8), d(9)])
    assert [round(day.value, 2) for day in results] == [0, 1000, 1100, 2400, 2280, 1800]
    assert [round(day.change, 6) for day in results] == [0, 0, 0.1, 0.090909, 0, 0.052632]
    assert accumulate(day.change for day in results)[-1] == pytest.approx(0.263158, abs=1e-6)


def test_split_does_not_look_like_profit_or_loss():
    # Preço de 20 virou 10 no desdobramento de 07/01; a série guardada já vem dividida.
    prices = {1: [(d(5), 10), (d(6), 11), (d(7), 11), (d(8), 12.1)]}
    history = PortfolioHistory([entry("buy", 5, "100", "20"), entry("split", 7, "100")], prices)
    results = history.results([d(2), d(5), d(6), d(7), d(8)])
    assert [round(day.value) for day in results] == [0, 2000, 2200, 2200, 2420]
    assert total_return(history, [d(2), d(5), d(6), d(7), d(8)]) == pytest.approx(0.21)


def test_informed_position_starts_from_the_market_value():
    # O preço médio de 5 é passado: o ganho antes da data informada não entra na conta.
    prices = {1: [(d(5), 10), (d(6), 11)]}
    history = PortfolioHistory([entry("initial_position", 5, "100", "5")], prices)
    assert total_return(history, [d(2), d(5), d(6)]) == pytest.approx(0.10)
    report = entry("initial_position", 5, "100", source=TransactionSource.POSITION)
    assert total_return(PortfolioHistory([report], prices), [d(5), d(6)]) == pytest.approx(0.10)


def test_switching_assets_and_selling_everything():
    prices = {1: [(d(5), 10), (d(6), 10), (d(7), 99)], 2: [(d(5), 20), (d(6), 20), (d(7), 22)]}
    history = PortfolioHistory(
        [
            entry("buy", 5, "100", "10"),
            entry("sell", 6, "100", "10"),
            entry("buy", 6, "50", "20", asset_id=2),
            entry("sell", 7, "50", "22", asset_id=2),
        ],
        prices,
    )
    assert total_return(history, [d(2), d(5), d(6), d(7)]) == pytest.approx(0.10)


def test_sale_without_history_does_not_change_the_return():
    prices = {1: [(d(5), 10), (d(6), 12)], 2: [(d(5), 10), (d(6), 10)]}
    history = PortfolioHistory(
        [entry("buy", 5, "100", "10", asset_id=2), entry("sell", 6, "30", "12")], prices
    )
    assert total_return(history, [d(2), d(5), d(6)]) == pytest.approx(0)


def test_day_contribution_discounts_purchases():
    prices = {1: [(d(5), 10), (d(6), 11)]}
    history = PortfolioHistory(
        [entry("buy", 5, "100", "10"), entry("buy", 6, "10", "10.50")], prices
    )
    # 100 × 1,00 do que já tinha + 10 × 0,50 do que comprou no dia
    assert history.day_contributions(d(5), d(6))[1] == pytest.approx(105)


def test_benchmarks_start_on_the_same_day():
    cdi = [(d(2), 0.05), (d(5), 0.05), (d(6), 0.06), (d(7), 0.05)]
    # A taxa de 05/01 rende até 06/01; a de 02/01 ficou antes do começo.
    assert cdi_accumulated(cdi, [d(5), d(6), d(7)]) == pytest.approx(
        [0, 0.0005, 1.0005 * 1.0006 - 1]
    )
    ibov = [(d(2), 100.0), (d(6), 110.0)]
    assert index_accumulated(ibov, [d(5), d(6)]) == pytest.approx([0, 0.1])
    assert index_accumulated([], [d(5)]) == [None]


def test_drawdown_with_what_is_left_to_recover():
    sessions = [d(5), d(6), d(7), d(8), d(9)]
    fall = max_drawdown(sessions, [0.0, 0.25, 0.0, 0.05, 0.20])
    assert (fall.start, fall.end) == (d(6), d(7))
    assert fall.change == pytest.approx(-0.20)
    assert fall.to_recover == pytest.approx(1.25 / 1.20 - 1)
    assert max_drawdown(sessions, [0.0, 0.25, 0.0, 0.05, 0.30]).to_recover == 0
    assert max_drawdown(sessions, [0.0, 0.1, 0.2, 0.3, 0.4]) is None


def test_beta_and_typical_move_of_current_holdings():
    days = [date.fromordinal(d(5).toordinal() + i) for i in range(80)]
    index, asset = [(days[0], 100.0)], [(days[0], 50.0)]
    for i, day in enumerate(days[1:]):
        move = 0.01 if i % 2 else -0.01
        index.append((day, index[-1][1] * (1 + move)))
        asset.append((day, asset[-1][1] * (1 + 1.5 * move)))
    changes = daily_changes({1: 1000.0}, {1: asset})
    assert beta(changes, index) == pytest.approx(1.5)
    assert typical_move(changes) == pytest.approx(0.015)
    assert typical_move(dict(list(changes.items())[:20])) is None
