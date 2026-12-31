"""Evolution of everything a person has, month by month and against the CDI."""

from bisect import bisect_right
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Protocol

from app.portfolio.off_exchange import IdleMoney

# Dia e valor do que entrou (+) ou saiu (-).
Flow = tuple[date, float]
# Quanto rende um real entre dois dias, em fração.
Growth = Callable[[date, date], float]


class Balance(Protocol):
    """Value at the end of ``day`` and the money that entered since the day before it in the
    list. ``Decimal`` in fixed income and funds, ``float`` in what has a market price."""

    day: date
    value: float
    net_flow: float


@dataclass(frozen=True, slots=True)
class Month:
    """``previous_value + contributions + result == value``, to the cent.

    ``contributions_total``: everything put in minus taken out, from the start to ``until``.
    ``income``: payouts that went to the bank account, outside the equation.
    """

    month: str
    until: date
    previous_value: float
    value: float
    contributions: float
    contributions_total: float
    result: float
    income: float

    @property
    def earned(self) -> float:
        return round(self.result + self.income, 2)


@dataclass(frozen=True, slots=True)
class PeriodAccount:
    """``previous_value + contributions + earned - income == value``, to the cent."""

    previous_value: float
    contributions: float
    earned: float
    income: float
    value: float


def period_account(months: Sequence[Month]) -> PeriodAccount:
    """The months added up: the bars and the account of a period tell the same story."""
    return PeriodAccount(
        previous_value=months[0].previous_value,
        contributions=round(sum(month.contributions for month in months), 2),
        earned=round(sum(month.earned for month in months), 2),
        income=round(sum(month.income for month in months), 2),
        value=months[-1].value,
    )


def month_ends(today: date, months: int) -> list[date]:
    """End of the month before the first one, end of each month, and ``today``."""
    ends = [today]
    for _ in range(months):
        ends.append(ends[-1].replace(day=1) - timedelta(days=1))
    return ends[::-1]


def monthly(
    days: Sequence[date],
    books: Sequence[Sequence[Balance]],
    flows: Sequence[Flow],
    total: float,
    income: Iterable[Flow] = (),
) -> list[Month]:
    """Join the books, which answered for the same ``days``.

    Args:
        flows: Everything that entered or left since the beginning, in any order.
        total: Value of everything today, as shown at the top of the screen; the last month
            ends on it.
        income: Payouts, by the day they were paid.

    Returns:
        Months from the one of the first flow on.
    """
    if not flows:
        return []
    started_on = min(day for day, _ in flows)
    accumulated = round(sum(amount for day, amount in flows if day <= days[0]), 2)
    values = [round(sum(float(book[i].value) for book in books), 2) for i in range(len(days))]
    values[-1] = round(total, 2)
    paid = list(income)
    months: list[Month] = []
    for i in range(1, len(days)):
        if days[i] < started_on:
            continue
        contributions = round(sum(float(book[i].net_flow) for book in books), 2)
        accumulated = round(accumulated + contributions, 2)
        months.append(
            Month(
                month=f"{days[i]:%Y-%m}",
                until=days[i],
                previous_value=values[i - 1],
                value=values[i],
                contributions=contributions,
                contributions_total=accumulated,
                result=round(values[i] - values[i - 1] - contributions, 2),
                income=round(sum(a for day, a in paid if days[i - 1] < day <= days[i]), 2),
            )
        )
    return months


def without_idle(
    start_value: float, moves: Iterable[Flow], idle: Iterable[IdleMoney]
) -> tuple[float, list[Flow]]:
    """The money whose value moves: what stopped leaves on the day it stopped."""
    idle = list(idle)
    stopped = [(day, -float(amount)) for money in idle for day, amount in money.moves]
    start_value -= sum(float(money.start_value) for money in idle)
    return max(round(start_value, 2), 0.0), [*moves, *stopped]


def average_capital(
    start_value: float, moves: Iterable[Flow], start: date, until: date
) -> float | None:
    """Money that was invested, on average, from ``start`` to ``until``.

    Each move counts for the part of the period it stayed (modified Dietz). ``None`` when
    nothing is left to divide by.
    """
    length = max((until - start).days, 1)
    average = start_value + sum(
        amount * min((until - day).days / length, 1.0) if until > start else amount
        for day, amount in moves
        if day <= until
    )
    return average if average > 0.005 else None


def spread_days(start: date, sessions: Sequence[date], until: date, count: int) -> list[date]:
    """At most ``count`` days, evenly spread: always ``start`` and ``until``."""
    days = [start, *(day for day in sessions if start < day < until), until]
    if len(days) <= count:
        return days
    step = (len(days) - 1) / (count - 1)
    return [days[round(i * step)] for i in range(count)]


def same_money(
    start_value: float, moves: Iterable[Flow], growth: Growth, days: Sequence[date]
) -> list[float]:
    """What the same money, on the same days, would have earned in an index.

    Args:
        start_value: Counts from the end of ``days[0]``; only later moves enter.
        moves: Deposits (+) and withdrawals (-). Payouts that went to the bank account are
            withdrawals too: the portfolio did not earn on them either.
        growth: How much the index makes of one real between two days, as a fraction.

    Returns:
        Money earned since ``days[0]`` at the end of each day.
    """
    # No mesmo dia, o que entra paga o que sai.
    by_day: dict[date, float] = defaultdict(float)
    for day, amount in moves:
        if day > days[0]:
            by_day[day] += amount
    balance, last, earned = start_value, days[0], 0.0
    at = {last: 0.0}
    for day in sorted(by_day.keys() | set(days)):
        interest = balance * growth(last, day)
        earned += interest
        # Uma carteira que ganhou do índice pode tirar mais do que ele teria: sobra zero.
        balance = max(balance + interest + by_day.get(day, 0.0), 0.0)
        last = day
        at[day] = earned
    return [at[day] for day in days]


def index_growth(closes: Sequence[tuple[date, float]]) -> Growth:
    """Growth of an index between the last closes known on two days, from the first one on."""
    dates = [day for day, _ in closes]

    def close(day: date) -> float:
        return closes[bisect_right(dates, day) - 1][1]

    return lambda start, end: close(end) / close(start) - 1


def to_cents[Key](amounts: Mapping[Key, float], total: float | None = None) -> dict[Key, float]:
    """Amounts in cents that add up to ``total``, or to their own rounded sum. The largest
    takes what is left."""
    rounded = {key: round(amount, 2) for key, amount in amounts.items()}
    if rounded:
        largest = max(rounded, key=lambda key: abs(rounded[key]))
        whole = round(sum(amounts.values()), 2) if total is None else total
        rest = whole - sum(rounded.values())
        rounded[largest] = round(rounded[largest] + rest, 2)
    return rounded
