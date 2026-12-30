"""Sales of each month, as the general income tax rule for a person in Brazil sees them.

It tells what was sold, the result and the losses to offset, and never the tax to pay:
tax withheld, day trades and losses older than the portfolio are not known here. Sources
read on 2026-12-30; "P&R" is the "Perguntas e Respostas IRPF 2026", from Receita Federal.
Details in docs/fases/2026-12-30-fase-6-mudancas-e-imposto.md.
"""

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

import pandas as pd

from app.market_data.calendar import last_session
from app.market_data.models import AssetClass, Market
from app.portfolio.ledger import walk
from app.portfolio.models import Transaction, TransactionKind

_ZERO = Decimal(0)


class TaxGroup(StrEnum):
    """Assets whose losses offset each other's gains."""

    COMMON = "common"
    FII = "fii"


# (início, limite), do mais recente para o mais antigo. Vale o mês da venda. Ganho com ações
# é isento quando o total vendido em ações no mês não passa disto.
# Lei 11.033/2004, art. 3º, I (desde 01/01/2005; antes disso não há regra modelada);
# IN RFB 1.585/2015, art. 59, I; P&R 707. Conferir a cada janeiro.
_STOCK_SALES_LIMITS = ((date.min, Decimal("20000.00")),)

# Prejuízo comum só abate ganho comum, e o de FII só ganho em FII: IN RFB 1.585/2015, arts. 64
# e 37, § 2º; P&R 709. O ReVar separa do mesmo jeito, com units no grupo comum e Fiagro junto
# de FII (o cadastro ainda não tem Fiagro: a venda aparece como ativo não reconhecido).
# https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/manual
_GROUPS = {
    AssetClass.STOCK: TaxGroup.COMMON,
    AssetClass.ETF: TaxGroup.COMMON,
    AssetClass.BDR: TaxGroup.COMMON,
    AssetClass.FII: TaxGroup.FII,
}


class LeftOut(StrEnum):
    """Why the result of a sale is not calculated."""

    # A isenção não vale para day trade (IN RFB 1.585/2015, art. 59, § 2º, I), que tem conta
    # própria. O arquivo da B3 não traz a corretora, então não dá para ter certeza.
    POSSIBLE_DAY_TRADE = "possible_day_trade"
    UNKNOWN_COST = "unknown_cost"
    MISSING_HISTORY = "missing_history"
    # A lei isenta "ações". Nenhuma fonte oficial lida diz se units contam como ação.
    UNIT = "unit"
    UNKNOWN_ASSET = "unknown_asset"


class SalesWarning(StrEnum):
    """What may change a result that was calculated."""

    BONUS_WITHOUT_COST = "bonus_without_cost"
    # ETF de renda fixa segue outra regra (IN RFB 1.585/2015, art. 28), e o cadastro não separa.
    ETF_TYPE_UNKNOWN = "etf_type_unknown"


@dataclass(frozen=True, slots=True)
class Sale:
    """One sale.

    Attributes:
        amount: Units times price, before fees: the limit is on the amount sold.
        asset_class: ``None`` when the symbol is not recognized.
        result: ``None`` when it is not calculated; then ``left_out`` tells why.
    """

    transaction: Transaction
    amount: Decimal
    asset_class: AssetClass | None
    result: Decimal | None
    left_out: LeftOut | None
    warnings: frozenset[SalesWarning] = frozenset()


@dataclass(frozen=True, slots=True)
class GroupResult:
    """One group in one month.

    Attributes:
        sales: Total sold, sales left out of the result included.
        result: Without the gain within the limit; ``None`` when nothing entered it.
        loss_balance: Loss still to offset at the end of the month.
    """

    sales: Decimal
    sales_count: int
    calculated_count: int
    result: Decimal | None
    losses_used: Decimal
    gain_after_losses: Decimal
    loss_balance: Decimal


@dataclass(frozen=True, slots=True)
class SalesMonth:
    """One month, with or without sales.

    Attributes:
        month: As ``2026-05``.
        stock_sales: Total compared to the limit. It includes possible day trades and units,
            whose place in the limit no official source settles: the total may be larger
            than the one of the rule, never smaller.
        gain_within_limit: Gain with stocks that the limit exempts; it uses no loss.
        payment_deadline: Only when some group has a gain after losses.
    """

    month: str
    is_closed: bool
    stock_sales: Decimal
    stock_sales_count: int
    stock_calculated_count: int
    stock_result: Decimal | None
    is_within_limit: bool
    gain_within_limit: Decimal
    groups: dict[TaxGroup, GroupResult]
    payment_deadline: date | None
    not_calculated: list[Sale]
    warnings: set[SalesWarning]

    @property
    def is_complete(self) -> bool:
        return not self.not_calculated

    @property
    def groups_with_gain(self) -> list[TaxGroup]:
        return [name for name, group in self.groups.items() if group.gain_after_losses]

    @property
    def has_gain_above_limit(self) -> bool:
        return not self.is_within_limit and (self.stock_result or 0) > 0


def stock_sales_limit(day: date) -> Decimal:
    return next(limit for start, limit in _STOCK_SALES_LIMITS if day >= start)


def sales_by_month(
    transactions: Iterable[Transaction], assets: Mapping[int, dict], today: date
) -> list[SalesMonth]:
    """Every month from the first transaction to ``today``, losses carried along.

    Args:
        transactions: Whole history of one real portfolio. Crypto has other rules and is
            ignored.
        assets: Registry rows by id, with ``symbol`` and ``asset_class``.
    """
    rows = [
        t
        for t in transactions
        if t.asset_id is None or assets[t.asset_id]["asset_class"] != AssetClass.CRYPTO
    ]
    if not rows:
        return []
    sales: dict[pd.Period, list[Sale]] = {}
    for sale in _sales(rows, assets):
        sales.setdefault(pd.Period(sale.transaction.trade_date, "M"), []).append(sale)

    losses = dict.fromkeys(TaxGroup, _ZERO)
    months = []
    for period in pd.period_range(min(t.trade_date for t in rows), today, freq="M"):
        month = _month(period, sales.get(period, []), losses, today)
        losses = {name: group.loss_balance for name, group in month.groups.items()}
        months.append(month)
    return months


def open_deadline(months: list[SalesMonth], today: date) -> SalesMonth | None:
    """The closed month whose payment deadline has not passed, if any."""
    return next(
        (
            m
            for m in reversed(months)
            if m.is_closed and m.payment_deadline and today <= m.payment_deadline
        ),
        None,
    )


def _sales(transactions: list[Transaction], assets: Mapping[int, dict]) -> Iterator[Sale]:
    bought = {(t.asset_id, t.trade_date) for t in transactions if t.kind is TransactionKind.BUY}
    for t in transactions:
        if t.asset_id is None and t.kind is TransactionKind.SELL:
            yield Sale(t, _cents(t.quantity * t.price), None, None, LeftOut.UNKNOWN_ASSET)

    with_free_bonus: set[int] = set()
    for step in walk(transactions):
        t = step.transaction
        if t.kind is TransactionKind.BONUS and not t.price:
            with_free_bonus.add(t.asset_id)
        elif t.kind is TransactionKind.INITIAL_POSITION:
            with_free_bonus.discard(t.asset_id)  # o custo informado substitui o anterior
        elif t.kind is TransactionKind.SELL:
            asset = assets[t.asset_id]
            asset_class = AssetClass(asset["asset_class"])
            left_out = None
            # Final 11 em ação é unit: ON e PN terminam de 3 a 8.
            if asset_class is AssetClass.STOCK and asset["symbol"].endswith("11"):
                left_out = LeftOut.UNIT
            elif (t.asset_id, t.trade_date) in bought:
                left_out = LeftOut.POSSIBLE_DAY_TRADE
            elif step.units_in_kind:
                left_out = LeftOut.MISSING_HISTORY
            elif step.realized is None:
                left_out = LeftOut.UNKNOWN_COST
            warnings = set()
            if asset_class is AssetClass.ETF:
                warnings.add(SalesWarning.ETF_TYPE_UNKNOWN)
            if t.asset_id in with_free_bonus and left_out is None:
                warnings.add(SalesWarning.BONUS_WITHOUT_COST)
            yield Sale(
                transaction=t,
                amount=_cents(t.quantity * t.price),
                asset_class=asset_class,
                result=None if left_out else step.realized,
                left_out=left_out,
                warnings=frozenset(warnings),
            )
        if not step.position.quantity:
            with_free_bonus.discard(t.asset_id)


def _month(
    period: pd.Period, sales: list[Sale], losses: dict[TaxGroup, Decimal], today: date
) -> SalesMonth:
    stocks = [s for s in sales if s.asset_class is AssetClass.STOCK]
    stock_sales = _sold(stocks)
    stock_result = _result(stocks)
    is_within_limit = stock_sales <= stock_sales_limit(period.start_time.date())
    is_exempt = is_within_limit and (stock_result or 0) > 0

    groups = {}
    for name in TaxGroup:
        own = [s for s in sales if s.asset_class and _GROUPS[s.asset_class] is name]
        # Ganho dentro do limite não gasta prejuízo; perda dentro do limite pode ser usada
        # depois (IN RFB 1.585/2015, art. 59, § 1º).
        result = _result(s for s in own if not (is_exempt and s.asset_class is AssetClass.STOCK))
        # Só abate no próprio mês ou depois: IN RFB 1.585/2015, art. 64; P&R 710.
        balance = losses[name] - (result or _ZERO)
        groups[name] = GroupResult(
            sales=_sold(own),
            sales_count=len(own),
            calculated_count=sum(s.result is not None for s in own),
            result=result,
            losses_used=min(losses[name], max(result or _ZERO, _ZERO)),
            gain_after_losses=max(-balance, _ZERO),
            loss_balance=max(balance, _ZERO),
        )
    has_gain = any(group.gain_after_losses for group in groups.values())
    return SalesMonth(
        month=str(period),
        is_closed=period < pd.Period(today, "M"),
        stock_sales=stock_sales,
        stock_sales_count=len(stocks),
        stock_calculated_count=sum(s.result is not None for s in stocks),
        stock_result=stock_result,
        is_within_limit=is_within_limit,
        gain_within_limit=stock_result if is_exempt else _ZERO,
        groups=groups,
        payment_deadline=_payment_deadline(period) if has_gain else None,
        not_calculated=sorted(
            (s for s in sales if s.left_out), key=lambda s: s.transaction.trade_date
        ),
        warnings={warning for s in sales for warning in s.warnings},
    )


def _payment_deadline(period: pd.Period) -> date | None:
    """Last banking day of the next month: IN RFB 1.585/2015, art. 56, § 5º; P&R 730.

    The B3 calendar stands in for the banks'. Both ended on the same day in every month from
    2016 to 2027, checked against the bank calendar of ``workalendar``. ``None`` before 2016.
    """
    return last_session(Market.B3, (period + 1).end_time.date())


def _sold(sales: Iterable[Sale]) -> Decimal:
    return sum((s.amount for s in sales), _ZERO)


def _result(sales: Iterable[Sale]) -> Decimal | None:
    results = [s.result for s in sales if s.result is not None]
    return _cents(sum(results)) if results else None


def _cents(value: Decimal) -> Decimal:
    """In cents: the unit price from the B3 file is rounded, and the residue of 1e-8 could
    put a sale of exactly R$ 20.000,00 above the limit."""
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)
