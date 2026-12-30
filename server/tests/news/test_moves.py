"""When a session counts as a strong move."""

from datetime import date, timedelta

from app.news.moves import Close, strong_moves

_START = date(2026, 9, 1)


def _closes(returns, adjusted=None):
    """Closes from daily returns in percent, starting at 100."""

    def path(changes):
        level = [100.0]
        for change in changes:
            level.append(level[-1] * (1 + change / 100))
        return level

    pairs = zip(path(returns), path(adjusted or returns), strict=True)
    return [Close(_START + timedelta(days=n), price, adj) for n, (price, adj) in enumerate(pairs)]


def _index(returns):
    return {close.day: close.price for close in _closes(returns)}


# Desvio-padrão de +1 e -1 alternados: cerca de 1.
_CALM = [1, -1] * 30


def test_move_beyond_two_deviations_of_the_previous_60_sessions():
    [move] = strong_moves(_closes([*_CALM, -3]), _index([0] * 61))
    assert (move.return_pct, move.benchmark_return_pct) == (-3, 0)
    assert move.day - move.previous_day == timedelta(days=1)


def test_move_within_the_usual_range_is_not_strong():
    assert strong_moves(_closes([*_CALM, -1.9]), _index([0] * 61)) == []


def test_fall_together_with_the_market_is_not_strong():
    assert strong_moves(_closes([*_CALM, -5]), _index([*[0] * 60, -5])) == []


def test_flat_price_while_the_market_falls_is_strong():
    [move] = strong_moves(_closes([*_CALM, 0]), _index([*[0] * 60, -4]))
    assert (move.return_pct, move.benchmark_return_pct) == (0, -4)


def test_less_than_60_sessions_says_nothing():
    assert strong_moves(_closes([*_CALM[:59], -9]), _index([0] * 60)) == []


def test_fund_that_copies_the_index_needs_one_point_of_difference():
    tiny = [0.01, -0.01] * 30
    assert strong_moves(_closes([*tiny, 0.9]), _index([0] * 61)) == []


def test_payout_is_not_a_fall():
    assert strong_moves(_closes([*_CALM, -6], adjusted=[*_CALM, 0]), _index([0] * 61)) == []


def test_session_without_the_index_is_skipped():
    index = _index([0] * 61)
    del index[max(index)]
    assert strong_moves(_closes([*_CALM, -9]), index) == []


def test_without_a_benchmark_the_asset_is_compared_with_itself():
    [move] = strong_moves(_closes([*_CALM, 5]))
    assert (move.return_pct, move.benchmark_return_pct) == (5, None)


def test_newest_first():
    moves = strong_moves(_closes([*_CALM, 5, 0, -5]), _index([0] * 63))
    assert [move.return_pct for move in moves] == [-5, 5]
