"""Payouts the person received or will receive.

Two sources: what B3 credited, from the imported file, and the payouts announced for each
asset, multiplied by the units held on the record date. The file wins: it has the money
that really arrived, already after tax.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal

from app.market_data.models import AssetClass
from app.portfolio.ledger import QuantityTimeline
from app.portfolio.models import Transaction, TransactionKind

# O crédito pode sair alguns dias depois da data anunciada.
_CREDIT_DELAY = timedelta(days=5)
_CENT = Decimal("0.01")

# Lei 15.270/2025: mais de R$ 50 mil no mês em dividendos da mesma empresa brasileira paga
# 10% sobre o total. Fontes em docs/design/Design.md, seção 8. Conferir a cada janeiro.
_DIVIDEND_TAX_START = date(2026, 1, 1)
_DIVIDEND_MONTHLY_LIMIT = Decimal(50_000)
_DIVIDEND_TAX_RATE = Decimal("0.10")


@dataclass(frozen=True, slots=True, kw_only=True)
class Income:
    """One payout of one asset, for the whole position.

    Attributes:
        kind: ``dividend``, ``jcp``, ``fii_income`` or ``other``.
        status: ``announced`` or ``paid``.
        net_amount: ``None`` when there is no rule to work the tax out.
        tax_status: ``exempt``, ``estimated``, ``unknown``, or ``reported`` when the amount
            is the one B3 informed.
        announced_on: Day the company approved the payout, when known.
        accrual_date: Day the payout belongs to in the return: the one after the record
            date, when the price drops, or the payment when the record date is unknown.
    """

    asset_id: int
    kind: str
    status: str
    quantity: Decimal
    gross_amount: Decimal
    net_amount: Decimal | None
    tax_status: str
    record_date: date | None
    payment_date: date | None
    accrual_date: date
    announced_on: date | None = None

    @property
    def known_amount(self) -> Decimal:
        return self.gross_amount if self.net_amount is None else self.net_amount


def build_income(
    transactions: Sequence[Transaction],
    assets: Mapping[int, dict],
    payouts: Mapping[int, list[dict]],
    periods: Iterable[tuple[date, date]],
) -> list[Income]:
    """Join both sources, without counting a payout twice.

    Args:
        assets: Registry rows by id, with ``symbol`` and ``asset_class``.
        payouts: Announced and paid payouts per unit, by asset.
        periods: Periods covered by the imported files; inside them only the file counts.
    """
    credited: dict[int, list[Transaction]] = defaultdict(list)
    for transaction in transactions:
        if transaction.kind.is_cash and transaction.asset_id in assets:
            credited[transaction.asset_id].append(transaction)
    periods, held = list(periods), QuantityTimeline(transactions)

    entries: list[Income] = []
    for asset_id, asset_payouts in payouts.items():
        waiting = credited[asset_id]
        for payout in sorted(asset_payouts, key=lambda p: p["record_date"]):
            paid_on = payout["payment_date"]
            row = _credited_row(payout, waiting, assets[asset_id]["asset_class"])
            if row is not None:
                waiting.remove(row)
                entries.append(_from_file(row, assets, payout["record_date"]))
                continue
            quantity = held.on(asset_id, payout["record_date"])
            covered = paid_on and any(start <= paid_on <= end for start, end in periods)
            if quantity and not (covered and payout["status"] == "paid"):
                entries.append(_from_payout(asset_id, payout, quantity))
    for rows in credited.values():
        entries += [_from_file(row, assets, None) for row in rows]
    return _with_dividend_tax(entries, assets)


def _credited_row(payout: dict, rows: list[Transaction], asset_class: str) -> Transaction | None:
    """The row of the file with the money of this payout."""
    paid_on = payout["payment_date"]
    if paid_on is None:
        return None
    near = [row for row in rows if abs(row.trade_date - paid_on) <= _CREDIT_DELAY]
    return min(
        near,
        key=lambda row: (
            _kind(row.kind, asset_class) != payout["kind"],
            abs((row.price or Decimal(0)) - payout["gross_per_unit"]),
        ),
        default=None,
    )


def _from_file(row: Transaction, assets: Mapping[int, dict], record_date: date | None) -> Income:
    gross = row.amount
    if row.kind is TransactionKind.JCP and row.price:
        gross = max(gross, (row.quantity * row.price).quantize(_CENT))
    return Income(
        asset_id=row.asset_id,
        kind=_kind(row.kind, assets[row.asset_id]["asset_class"]),
        status="paid",
        quantity=row.quantity,
        gross_amount=gross,
        net_amount=row.amount,
        tax_status="reported",
        record_date=record_date,
        payment_date=row.trade_date,
        accrual_date=record_date + timedelta(days=1) if record_date else row.trade_date,
    )


def _from_payout(asset_id: int, payout: dict, quantity: Decimal) -> Income:
    net = payout["net_per_unit"]
    return Income(
        asset_id=asset_id,
        kind=str(payout["kind"]),
        status=payout["status"],
        quantity=quantity,
        gross_amount=(quantity * payout["gross_per_unit"]).quantize(_CENT),
        net_amount=None if net is None else (quantity * net).quantize(_CENT),
        tax_status=str(payout["tax_status"]),
        record_date=payout["record_date"],
        payment_date=payout["payment_date"],
        accrual_date=payout["record_date"] + timedelta(days=1),
        announced_on=payout.get("approved_on"),
    )


def _with_dividend_tax(entries: list[Income], assets: Mapping[int, dict]) -> list[Income]:
    """Apply the monthly limit on dividends, which depends on the whole position."""

    def company_month(entry: Income) -> tuple | None:
        if (
            entry.kind != "dividend"
            or entry.payment_date is None
            or entry.payment_date < _DIVIDEND_TAX_START
            or assets[entry.asset_id]["asset_class"] != AssetClass.STOCK
        ):
            return None
        # ON, PN e unit da mesma empresa têm os mesmos quatro primeiros caracteres.
        company = assets[entry.asset_id]["symbol"][:4]
        return company, entry.payment_date.year, entry.payment_date.month

    totals: dict[tuple, Decimal] = defaultdict(Decimal)
    for entry in entries:
        if key := company_month(entry):
            totals[key] += entry.gross_amount
    return [
        replace(
            entry,
            net_amount=(entry.gross_amount * (1 - _DIVIDEND_TAX_RATE)).quantize(_CENT),
            tax_status="estimated",
        )
        if entry.tax_status == "exempt"
        and (key := company_month(entry))
        and totals[key] > _DIVIDEND_MONTHLY_LIMIT
        else entry
        for entry in entries
    ]


def _kind(kind: TransactionKind, asset_class: str) -> str:
    if kind in (TransactionKind.DIVIDEND, TransactionKind.JCP):
        return kind.value
    if kind is TransactionKind.INCOME and asset_class == AssetClass.FII:
        return "fii_income"
    return "other"
