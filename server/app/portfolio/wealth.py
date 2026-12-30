"""Evolution of everything a person has, month by month."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Protocol


class Balance(Protocol):
    """Value at the end of ``day`` and the money that entered since the day before it in the
    list. ``Decimal`` in fixed income and funds, ``float`` in what has a market price."""

    day: date
    value: float
    net_flow: float


@dataclass(frozen=True, slots=True)
class Month:
    """``previous_value + contributions + result == value``, to the cent."""

    month: str
    until: date
    previous_value: float
    value: float
    contributions: float
    result: float


def month_ends(today: date, months: int) -> list[date]:
    """End of the month before the first one, end of each month, and ``today``."""
    ends = [today]
    for _ in range(months):
        ends.append(ends[-1].replace(day=1) - timedelta(days=1))
    return ends[::-1]


def monthly(days: Sequence[date], books: Sequence[Sequence[Balance]], total: float) -> list[Month]:
    """Join the books, which answered for the same ``days``.

    Args:
        total: Value of everything today, as shown at the top of the screen; the last month
            ends on it.

    Returns:
        Months from the first one with money in it.
    """
    values = [round(sum(float(book[i].value) for book in books), 2) for i in range(len(days))]
    values[-1] = round(total, 2)
    months: list[Month] = []
    for i in range(1, len(days)):
        contributions = round(sum(float(book[i].net_flow) for book in books), 2)
        if not (months or values[i - 1] or values[i] or contributions):
            continue
        months.append(
            Month(
                month=f"{days[i]:%Y-%m}",
                until=days[i],
                previous_value=values[i - 1],
                value=values[i],
                contributions=contributions,
                result=round(values[i] - values[i - 1] - contributions, 2),
            )
        )
    return months
