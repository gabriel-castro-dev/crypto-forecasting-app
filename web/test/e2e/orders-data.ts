import type { Route } from '@playwright/test'
import type { Order, OrderDetail, OrderIn, OrderPreview, OrderPreviewIn, Simulation } from '../../app/types/orders'
import type { FakeApi } from './fixtures'
import { reply } from './fixtures'

/** "Agora" dos testes de ordens: antes da abertura de 30/12. */
export const NOW = new Date('2026-12-30T08:30:00-03:00')

const NAMES: Record<string, string> = { ITUB4: 'Itaú Unibanco', WEGE3: 'WEG', VALE3: 'Vale', MGLU3: 'Magazine Luiza', BBAS3: 'Banco do Brasil', BTCUSDT: 'BTCUSDT' }
const CLASSES: Record<string, Order['asset_class']> = { BTCUSDT: 'crypto' }
const PRICES: Record<string, number> = { ITUB4: 38.42, BTCUSDT: 98_123.4 }
const HELD = 200

function lots(symbol: string, quantity: number): Pick<Order, 'broker_lots' | 'broker_symbol' | 'lot_kind'> {
  if (symbol === 'BTCUSDT') return { broker_lots: [], broker_symbol: null, lot_kind: null }
  const odd = quantity % 100
  const list = [{ symbol, quantity: quantity - odd }, { symbol: `${symbol}F`, quantity: odd }].filter(lot => lot.quantity)
  return { broker_lots: list, broker_symbol: list[0]!.symbol, lot_kind: list.length > 1 ? 'mixed' : odd ? 'fractional' : 'standard' }
}

export function order(id: number, fields: Partial<Order> & Pick<Order, 'symbol' | 'executor' | 'state' | 'quantity'>): Order {
  const waiting = fields.state === 'handed_off'
  return {
    id: `00000000-0000-4000-8000-${String(id).padStart(12, '0')}`,
    market: 'b3', name: NAMES[fields.symbol] ?? fields.symbol, asset_class: CLASSES[fields.symbol] ?? 'stock', currency: 'BRL', side: 'buy', order_type: 'market', limit_price: null,
    valid_until: '2027-01-08', reject_reason: null, confirmed_at: '2026-12-28T18:00:00Z', executes_at: null, reference_price: 38.42,
    estimated_costs: 1.15, total: 3843.15, executed_quantity: null, executed_price: null, executed_costs: null, executed_on: null,
    ...lots(fields.symbol, fields.quantity),
    needs_answer: waiting, can_cancel: waiting || fields.state === 'pending', can_mark_executed: waiting || (fields.executor === 'prepared' && fields.state === 'expired'),
    cancel_requested: false,
    ...fields,
  }
}

export const ORDERS: Order[] = [
  order(1, { symbol: 'WEGE3', executor: 'prepared', state: 'handed_off', quantity: 150, order_type: 'limit', limit_price: 46.5, total: 6977.09, valid_until: '2026-12-30' }),
  order(2, { symbol: 'WEGE3', executor: 'prepared', state: 'filled', quantity: 20, total: 916.27, executed_quantity: 20, executed_price: 45.8, executed_costs: 0.27, executed_on: '2026-12-11' }),
  order(3, { symbol: 'BBAS3', executor: 'prepared', state: 'expired', quantity: 30, order_type: 'limit', limit_price: 22, total: 660.2, valid_until: '2026-11-06' }),
  order(4, { symbol: 'ITUB4', executor: 'simulated', state: 'pending', quantity: 100, executes_at: '2026-12-30T13:00:00Z' }),
  order(5, { symbol: 'VALE3', executor: 'simulated', state: 'filled', quantity: 40, total: 2276.68, executed_quantity: 40, executed_price: 56.9, executed_costs: 0.68, executed_on: '2026-12-02' }),
  order(6, { symbol: 'MGLU3', executor: 'simulated', state: 'rejected', quantity: 500, total: 3050.92, reject_reason: 'insufficient_balance' }),
]

export const SIMULATIONS: Simulation[] = [
  {
    market: 'b3', currency: 'BRL', portfolio_id: 'p-sim', initial_balance: 10_000, cost_pct: 0.03, free_balance: 3_880.17, reserved_balance: 3_843.15, invested_value: 2_452, result_pct: 1.75, start_date: '2026-12-02',
    positions: [{ symbol: 'VALE3', name: 'Vale', asset_class: 'stock', quantity: 40, average_price: 56.92, price: 61.3, value: 2_452, result_pct: 7.7 }],
  },
  { market: 'crypto', currency: 'USDT', portfolio_id: null, initial_balance: 2_000, cost_pct: 0.1, free_balance: 2_000, reserved_balance: 0, invested_value: 0, result_pct: 0, start_date: null, positions: [] },
]

const cents = (value: number) => Number(value.toFixed(2))

/** As contas do servidor que a tela só repete. */
function preview(body: OrderPreviewIn): OrderPreview {
  const crypto = body.market === 'crypto'
  const reference = PRICES[body.symbol]!
  const price = body.limit_price ?? reference
  const cost_pct = crypto ? 0.1 : 0.03
  const quantity = body.quantity ?? (crypto
    ? Number((body.amount! / (price * (1 + cost_pct / 100))).toFixed(8))
    : Math.floor(body.amount! / (price * (1 + cost_pct / 100))))
  const estimated_costs = cents(quantity * price * cost_pct / 100)
  const buying = body.side === 'buy'
  const total = cents(quantity * price + (buying ? estimated_costs : -estimated_costs))
  const simulated = body.executor === 'simulated'
  const free = crypto ? 2_000 : 6_158
  const after = cents(free + (buying ? -total : total))
  const available = simulated && crypto ? 0 : HELD
  let refusal: string | null = null
  if (simulated && after < 0) refusal = `Faltam R$ ${Math.abs(after).toFixed(2).replace('.', ',')} de saldo simulado. Diminua a quantidade.`
  if (!buying && quantity > available) refusal = `Você tem ${available} ${body.symbol}. Informe até ${available}.`
  return {
    executor: body.executor, market: body.market ?? 'b3', symbol: body.symbol, name: NAMES[body.symbol]!, currency: crypto ? 'USDT' : 'BRL', side: body.side,
    order_type: body.order_type ?? 'market', quantity, limit_price: body.limit_price ?? null, valid_until: body.valid_until ?? '2027-01-14',
    reference_price: reference, reference_date: crypto ? null : '2026-12-29', reference_at: crypto ? '2026-12-30T11:00:00Z' : null, cost_pct, estimated_costs, total,
    available_quantity: available, executes_at: simulated ? (crypto ? '2026-12-31T00:00:00Z' : '2026-12-30T13:00:00Z') : null, balance_after: simulated ? after : null,
    ...lots(body.symbol, quantity), broker_lots: lots(body.symbol, quantity).broker_lots ?? [],
    weight_before_pct: crypto ? null : 19.8, weight_after_pct: crypto ? null : 27, refusal,
  }
}

/** Liga as rotas de ordens. `sent` guarda cada confirmação recebida, na ordem. */
export function serveOrders(api: FakeApi, options: { orders?: Order[], simulations?: Simulation[] } = {}) {
  const orders = [...(options.orders ?? ORDERS)]
  const sent: OrderIn[] = []
  const executed: Record<string, unknown>[] = []
  const byKey = new Map<string, OrderDetail>()
  const json = (route: Route) => route.request().postDataJSON() as never

  const detail = (row: Order): OrderDetail => ({ ...row, events: [{ event: row.executor === 'prepared' ? 'handed_off' : 'pending', at: row.confirmed_at }, ...(['pending', 'handed_off'].includes(row.state) ? [] : [{ event: row.state, at: '2026-12-29T09:00:00Z' }])] })
  function put(row: Order) {
    const i = orders.findIndex(other => other.id === row.id)
    if (i < 0) orders.unshift(row)
    else orders[i] = row
    api.answers[`GET /orders/${row.id}`] = () => detail(row)
    api.answers[`POST /orders/${row.id}/cancel`] = () => detail(put({ ...row, state: 'cancelled', needs_answer: false, can_cancel: false, can_mark_executed: false, executes_at: null }))
    api.answers[`POST /orders/${row.id}/not_executed`] = () => detail(put({ ...row, state: row.state === 'handed_off' ? 'cancelled' : row.state, needs_answer: false, can_cancel: false }))
    api.answers[`POST /orders/${row.id}/executed`] = (route: Route) => {
      const body = json(route) as { quantity: number, price: number, date: string }
      executed.push(body)
      return detail(put({ ...row, state: 'filled', executed_quantity: body.quantity, executed_price: body.price, executed_costs: 1, executed_on: body.date, needs_answer: false, can_cancel: false, can_mark_executed: false }))
    }
    return row
  }
  for (const row of [...orders]) put(row)

  api.answers['GET /assets/b3/ITUB4'] = { market: 'b3', symbol: 'ITUB4', name: NAMES.ITUB4, asset_class: 'stock', currency: 'BRL', forecast_enabled: true, last_bar: { trade_date: '2026-12-29', open: 38, high: 38.6, low: 37.9, close: 38.42, adj_close: 38.42, volume: 21_000_000, source: 'teste' } }
  api.answers['GET /orders'] = () => orders
  api.answers['GET /simulations'] = options.simulations ?? SIMULATIONS
  api.answers['POST /orders/preview'] = (route: Route) => preview(json(route))
  /** Grava e devolve; a mesma chave devolve a mesma ordem. */
  function place(body: OrderIn): OrderDetail {
    sent.push(body)
    const known = byKey.get(body.idempotency_key)
    if (known) return known
    const { reference_date: _d, reference_at: _a, cost_pct: _c, available_quantity: _q, balance_after: _b, weight_after_pct: _w, weight_before_pct: _x, refusal: _r, ...facts } = preview(body)
    const row = put(order(100 + byKey.size, { ...facts, state: body.executor === 'prepared' ? 'handed_off' : 'pending', confirmed_at: NOW.toISOString(), reference_price: facts.reference_price ?? 0 }))
    byKey.set(body.idempotency_key, detail(row))
    return detail(row)
  }
  api.answers['POST /orders'] = (route: Route) => place(json(route))
  return { sent, executed, place, orders, created: byKey }
}

export const notReady = reply(503, { detail: 'Ordens ainda não estão disponíveis.' })
