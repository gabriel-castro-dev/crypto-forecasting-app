"""Evolution of everything a person has, month by month and against the CDI."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from math import expm1
from typing import Protocol

from app.portfolio.fixed_income import CdiIndex

# Dia e valor do que entrou (+) ou saiu (-).
Flow = tuple[date, float]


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
    """

    month: str
    until: date
    previous_value: float
    value: float
    contributions: float
    contributions_total: float
    result: float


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
) -> list[Month]:
    """Join the books, which answered for the same ``days``.

    Args:
        flows: Everything that entered or left since the beginning, in any order.
        total: Value of everything today, as shown at the top of the screen; the last month
            ends on it.

    Returns:
        Months from the one of the first flow on.
    """
    if not flows:
        return []
    started_on = min(day for day, _ in flows)
    accumulated = round(sum(amount for day, amount in flows if day <= days[0]), 2)
    values = [round(sum(float(book[i].value) for book in books), 2) for i in range(len(days))]
    values[-1] = round(total, 2)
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
            )
        )
    return months


def cdi_earnings(
    start: date, start_value: float, flows: Iterable[Flow], cdi: CdiIndex, today: date
) -> float:
    """What the same money, on the same days, would have made at 100% of the CDI.

    Args:
        start: ``start_value`` counts from the end of this day; only later flows enter.
        flows: Deposits (+) and withdrawals (-). Payouts that went to the bank account are
            withdrawals too: the portfolio did not earn on them either.
    """
    balance, last, earned = start_value, start, 0.0
    # No mesmo dia, o que entra vem antes do que sai.
    later = sorted((f for f in flows if f[0] > start), key=lambda flow: (flow[0], -flow[1]))
    for day, amount in [*later, (today, 0.0)]:
        interest = balance * expm1(cdi.log_growth(last, day))
        earned += interest
        # Uma carteira que ganhou do CDI pode tirar mais do que o CDI teria: sobra zero.
        balance = max(balance + interest + amount, 0.0)
        last = day
    return earned


def to_cents(amounts: Mapping[int, float]) -> dict[int, float]:
    """Amounts in cents that add up to the rounded total; the largest takes what is left."""
    rounded = {key: round(amount, 2) for key, amount in amounts.items()}
    if rounded:
        largest = max(rounded, key=lambda key: abs(rounded[key]))
        rest = round(sum(amounts.values()), 2) - sum(rounded.values())
        rounded[largest] = round(rounded[largest] + rest, 2)
    return rounded
