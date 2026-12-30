"""Rules of an order that depend only on the market: costs, lots, quantity and dates."""

from dataclasses import dataclass
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Literal

from app.market_data.models import AssetClass, Market
from app.orders.models import Side

LotKind = Literal["standard", "fractional", "mixed"]

_STOCK_LOT = Decimal(100)
_QUANTITY_STEP = {Market.B3: Decimal(1), Market.CRYPTO: Decimal("1e-8")}


@dataclass(frozen=True, slots=True)
class SimulationDefaults:
    initial_balance: Decimal
    cost_pct: Decimal


# Custos: B3, negociação e liquidação de pessoa física, sem corretagem; Binance, taxa comum do
# mercado à vista. Fontes em docs/fases/2026-12-28-fase-5-ordens-simuladas.md.
DEFAULTS = {
    Market.B3: SimulationDefaults(Decimal(10_000), Decimal("0.03")),
    Market.CRYPTO: SimulationDefaults(Decimal(2_000), Decimal("0.1")),
}


def cents(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


def trade_costs(quantity: Decimal, price: Decimal, cost_pct: Decimal) -> Decimal:
    return cents(quantity * price * cost_pct / 100)


def order_total(side: Side, quantity: Decimal, price: Decimal, costs: Decimal) -> Decimal:
    """Money that leaves in a purchase or arrives from a sale, as the screen shows it."""
    return cents(quantity * price + (costs if side == Side.BUY else -costs))


def quantity_for(amount: Decimal, price: Decimal, cost_pct: Decimal, market: Market) -> Decimal:
    """Largest quantity whose total, costs included, fits in ``amount``."""
    return (amount / (price * (1 + cost_pct / 100))).quantize(_QUANTITY_STEP[market], ROUND_FLOOR)


def broker_lots(asset: dict, quantity: Decimal) -> tuple[LotKind, list[tuple[str, Decimal]]]:
    """What to type at the broker: ``(symbol, quantity)`` of each order.

    Stocks trade in lots of 100, and what is left goes to the odd-lot market, from 1 to 99,
    whose symbol ends in F. ETFs, FIIs and BDRs trade one by one.
    """
    symbol = asset["symbol"]
    if asset["asset_class"] != AssetClass.STOCK:
        return "standard", [(symbol, quantity)]
    odd = quantity % _STOCK_LOT
    lots = [(symbol, quantity - odd), (f"{symbol}F", odd)]
    kind: LotKind = "mixed" if odd and quantity > odd else "fractional" if odd else "standard"
    return kind, [(code, units) for code, units in lots if units]
