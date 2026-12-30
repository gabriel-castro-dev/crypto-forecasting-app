import type { Wealth } from '../../app/types/portfolio'
import type { FakeApi } from './fixtures'

/** Carteira dos mockups da v4 (docs/design/prototypes/v4/src/data.mjs). Nenhum número é real. */
export const PORTFOLIO_ID = '22222222-2222-4222-8222-222222222222'
export const PORTFOLIO = `/portfolios/${PORTFOLIO_ID}`

const ROWS: [string, string, string, number, number, number, number][] = [
  ['ITUB4', 'Itaú Unibanco', 'stock', 200, 31.8, 38.42, 1.12],
  ['HGLG11', 'Pátria Log', 'fii', 35, 158.4, 162.3, 0.21],
  ['BOVA11', 'iShares Ibovespa', 'etf', 40, 118.7, 141.9, 0.58],
  ['WEGE3', 'WEG', 'stock', 120, 38.9, 47.15, 1.94],
  ['KNCR11', 'Kinea Rendimentos', 'fii', 50, 101.2, 104.86, 0.08],
  ['PETR4', 'Petrobras', 'stock', 150, 33.1, 31.06, -2.14],
  ['AAPL34', 'Apple', 'bdr', 60, 52.3, 71.44, 0.73],
]
const total = ROWS.reduce((sum, [, , , units, , price]) => sum + units * price, 0)
const money = (value: number) => Math.round(value * 100) / 100

/** O dia de hoje deslocado, `AAAA-MM-DD`: as telas comparam com a data do aparelho. */
export const day = (offset: number) => new Date(Date.now() + offset * 86_400_000).toISOString().slice(0, 10)
const year = new Date().getFullYear()

export const summary = {
  total: money(total),
  invested: 34483,
  day_change: 170.79,
  day_change_pct: 0.44,
  session_date: day(-1),
  last_transaction_date: day(-20),
  unpriced_count: 0,
  positions: ROWS.map(([symbol, name, asset_class, quantity, average_price, price, change]) => {
    const value = quantity * price
    return {
      market: 'b3', symbol, name, asset_class, quantity, average_price, price, price_date: day(-1), value: money(value), invested: quantity * average_price,
      weight_pct: value / total * 100, day_change_pct: change, day_contribution: money(value - value / (1 + change / 100)),
      result: money(value - quantity * average_price), result_pct: (price / average_price - 1) * 100, has_missing_history: false,
    }
  }),
  year: { start_date: `${year}-01-01`, return_pct: 11.8, cdi_pct: 13.9, ibov_pct: 3.2 },
  open_issues: { unrecognized: [] as object[], differences: [] as object[] },
}

export const empty = { ...summary, total: 0, invested: 0, day_change: null, day_change_pct: null, session_date: null, last_transaction_date: null, positions: [], year: null }

/** O mesmo dinheiro de um `/summary` como o Início o recebe: só bolsa, sem história nem faixa. */
export function wealthOf(from: typeof summary | typeof empty): Wealth {
  const date = from.session_date
  return {
    portfolio_id: PORTFOLIO_ID, name: 'Minha carteira', total: from.total, invested: from.invested, result: null, result_pct: null, value_date: date, oldest_value_date: date,
    classes: date ? [{ asset_class: 'stock', value: from.total, weight_pct: 100, invested: from.invested, items_count: from.positions.length, value_date: date, oldest_value_date: date, is_estimated: false }] : [],
    unavailable_classes: [], incomplete: [], started_on: date ? `${year}-01-05` : null, months: [], history_left_out: [], year: null, upcoming: [], projections: [],
    day: null,
  }
}

const payout = (symbol: string, kind: string, gross: number, net: number, pays: number) => ({
  symbol, name: symbol, kind, status: 'announced', quantity: 50, gross_amount: gross, net_amount: net,
  tax_status: gross === net ? 'exempt' : 'estimated', record_date: day(0), payment_date: day(pays),
})

export const income = {
  has_announcements: true,
  upcoming_30d: { amount: 120.29, has_unknown_tax: false },
  upcoming_30d_until: day(30),
  upcoming: [
    payout('KNCR11', 'fii_income', 52.5, 52.5, 15),
    payout('HGLG11', 'fii_income', 38.5, 38.5, 16),
    payout('ITUB4', 'jcp', 35.5, 29.29, 30),
    { ...payout('WEGE3', 'dividend', 21, 21, 0), payment_date: null },
  ],
  received: [{ ...payout('BOVA11', 'other', 96, 96, -10), status: 'paid', tax_status: 'reported', payment_date: `${year}-01-10` }],
  received_by_month: [71, 64, 188, 66, 142, 69, 73, 211, 68, 70, 126, 96]
    .map((amount, i) => ({ month: `${year}-${String(i + 1).padStart(2, '0')}`, amount, has_unknown_tax: false })),
}

const signal = (symbol: string, kind: string, reason_values: object) => ({ symbol, name: symbol, kind, reason_values, date: day(-1), horizon_sessions: 21, is_fallback: false, is_new: true })
export const signals = [signal('WEGE3', 'risk_up', { volatility: 38, usual_volatility: 27 })]

export const performance = {
  period: 'ytd',
  start_date: `${year}-01-01`,
  from_position_only: false,
  points: Array.from({ length: 250 }, (_, i) => {
    const date = new Date(Date.UTC(year, 0, 2) + i * 1.45 * 86_400_000).toISOString().slice(0, 10)
    const wave = Math.sin(i / 14) * 2.4 * Math.sin(i / 249 * Math.PI)
    return { date, portfolio_pct: i / 249 * 11.8 + wave, cdi_pct: i / 249 * 13.9, ibov_pct: i / 249 * 3.2 + wave * 2 }
  }),
  invested: 34483,
  market_value: money(total),
  realized_result: 0,
  income_received: 1244,
  total_result: money(total - 34483 + 1244),
  left_out: [] as string[],
}

export const risk = {
  positions_count: 7,
  top_position: { symbol: 'ITUB4', weight_pct: 19.8 },
  top3_weight_pct: 49,
  equal_weight_pct: 14.3,
  sector_weights: [['Bancos', 19.8], ['Bens industriais', 14.5], ['Petróleo, gás e biocombustíveis', 12]]
    .map(([sector, weight_pct]) => ({ sector, asset_class: null as string | null, weight_pct }))
    .concat([{ sector: null as never, asset_class: 'fii', weight_pct: 28.1 }, { sector: null as never, asset_class: 'etf', weight_pct: 14.6 }, { sector: null as never, asset_class: 'bdr', weight_pct: 11 }]),
  class_weights: [],
  daily_move_pct: 0.9,
  daily_move_amount: 350,
  drop_if_ibov_minus_10_pct: -7,
  drawdown: { max_drawdown_pct: -12.4, start_date: '2026-10-14', end_date: '2026-10-26', to_recover_pct: 1.8 },
}

export const preview = {
  files: [{ file_name: 'movimentacao.xlsx', report_type: 'movements', error: null, ignored: 3, rejected: [{ row: 18, reason: 'OIBR3: "Cisão" ainda não é calculado pelo app' }] }],
  new: 34,
  existing: 3,
  unrecognized: 1,
  lines: Array.from({ length: 34 }, (_, i) => ({ trade_date: day(-19 - i), kind: i % 4 === 1 ? 'dividend' : 'buy', symbol: ['WEGE3', 'ITUB4', 'KNCR11'][i % 3], quantity: 20 + i, price: i % 4 === 1 ? 0.84 : 45.8, amount: null })),
  unrecognized_symbols: [{ source_symbol: 'ELET3', quantity: 40, first_date: '2021-03-10', suggested_symbol: null }],
}

/** Liga as rotas de carteira com a pessoa já tendo ativos. */
export function withPortfolio(api: FakeApi) {
  Object.assign(api.answers, {
    'GET /portfolios': [{ id: PORTFOLIO_ID, name: 'Minha carteira', kind: 'real', created_at: '2026-01-01T00:00:00Z' }],
    [`GET ${PORTFOLIO}/summary`]: summary,
    [`GET ${PORTFOLIO}/wealth`]: wealthOf(summary),
    [`GET ${PORTFOLIO}/income`]: income,
    [`GET ${PORTFOLIO}/signals`]: signals,
    [`GET ${PORTFOLIO}/performance`]: performance,
    [`GET ${PORTFOLIO}/risk`]: risk,
    [`GET ${PORTFOLIO}/transactions`]: [],
    'GET /freshness': [],
  })
}

/** Pessoa nova: sem carteira até o primeiro `POST /portfolios`. */
export function withoutPortfolio(api: FakeApi) {
  let created = false
  const portfolio = { id: PORTFOLIO_ID, name: 'Minha carteira', kind: 'real', created_at: '2026-01-01T00:00:00Z' }
  withPortfolio(api)
  Object.assign(api.answers, {
    'GET /portfolios': () => (created ? [portfolio] : []),
    'POST /portfolios': () => {
      created = true
      return portfolio
    },
    [`GET ${PORTFOLIO}/summary`]: empty,
    [`GET ${PORTFOLIO}/wealth`]: wealthOf(empty),
  })
}
