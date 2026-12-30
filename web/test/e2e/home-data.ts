import type { components } from '../../app/types/openapi'
import type { Upcoming, Wealth } from '../../app/types/portfolio'
import type { FakeApi } from './fixtures'
import { PORTFOLIO, PORTFOLIO_ID, summary } from './portfolio-data'

/** Os números do desenho aprovado (docs/design/mockups/v5/final). Nenhum é real. */
export const HOME_NOW = new Date('2026-12-30T17:05:00Z')
type Month = Wealth['months'][number]
type Notice = components['schemas']['NoticeOut']

const month = (i: number) => `2026-${String(i + 1).padStart(2, '0')}`
const until = (i: number) => (i === 11 ? '2026-12-30' : new Date(Date.UTC(2026, i + 1, 0)).toISOString().slice(0, 10))

/** Meses a partir do valor, do que rendeu e do que a pessoa tinha colocado até ali. `null`: antes da carteira. */
function months(values: (number | null)[], earned: (number | null)[], invested: (number | null)[], before = 0): Month[] {
  return values.map((value, i) => {
    if (value === null) return { exists: false, month: month(i), until: until(i) }
    const contributions = invested[i]! - (invested[i - 1] ?? (i ? 0 : invested[0]!))
    return {
      exists: true, month: month(i), until: until(i), is_partial: i === 11, previous_value: values[i - 1] ?? before, value, contributions, result: earned[i]!, income: 0,
      earned: earned[i]!, contributions_total: invested[i]!, has_informed_positions: false, is_estimated: false,
    }
  })
}
const row = (asset_class: Wealth['classes'][number]['asset_class'], value: number, value_date: string, items_count = 1): Wealth['classes'][number] => ({
  asset_class, value, value_date, oldest_value_date: value_date, weight_pct: 0, invested: value, result: 0, result_pct: 0, items_count, is_estimated: false,
})
const item = (symbol: string, asset_class: 'stock' | 'etf' | 'bdr' | 'fii', change: number, change_pct: number) => ({ symbol, name: symbol, asset_class, change, change_pct })
const falls = (key: string, asset_class: Upcoming['asset_class'], kind: Upcoming['kind'], date: string, amount: number, over: Partial<Upcoming> = {}): Upcoming => ({
  key, name: key, asset_class, kind, date, amount, basis: kind === 'maturity' ? 'estimated' : 'announced', tax: 'exempt', ...over,
})
type Projection = Wealth['projections'][number]
const projection = (horizon_months: 1 | 3, target_date: string, whole: Projection['whole'], over: Partial<Projection> = {}): Projection => ({
  horizon_months, horizon_sessions: horizon_months * 21, target_date, whole, confidence_pct: 80, covered_value: 74600, covered_pct: 86.4, represents_portfolio: true,
  lower: 0, middle: 0, upper: 0, lower_change: 0, middle_change: 0, upper_change: 0, lower_change_pct: 0, middle_change_pct: 0, upper_change_pct: 0, uses_historical_ranges: false,
  left_out: [
    { key: '1', name: 'Litoral Crédito Privado', asset_class: 'fund', value: 6665.27, reason: 'no_forecast' },
    { key: '2', name: 'Serra Azul Multimercado', asset_class: 'fund', value: 5081.56, reason: 'no_forecast' },
  ],
  ...over,
})

export const wealth: Wealth = {
  portfolio_id: PORTFOLIO_ID,
  name: 'Longo prazo',
  total: 86370.14,
  invested: 76487.9,
  result: 9882.24,
  result_pct: 12.9,
  value_date: '2026-12-29',
  oldest_value_date: '2026-12-28',
  classes: [
    row('fixed_income', 33376.87, '2026-12-29', 4), row('stock', 17644, '2026-12-29', 3), row('fii', 11769.8, '2026-12-29', 2),
    { ...row('fund', 11746.83, '2026-12-29', 2), oldest_value_date: '2026-12-28' }, row('etf', 8978.24, '2026-12-29', 2), row('bdr', 2854.4, '2026-12-29'),
  ],
  unavailable_classes: [],
  incomplete: [],
  started_on: '2023-04-10',
  months: months(
    [62743, 63925, 66560, 67237, 71742, 72380, 75598, 75352, 78993, 82179, 83285, 86370.14],
    [1146, -217, 1322, 778, 1646, -761, 1819, -32, 1242, 1787, -276, 1750],
    [60500, 62000, 63500, 63500, 66500, 68000, 69500, 69500, 72000, 73500, 75000, 76500], 59700),
  history_left_out: [],
  day: {
    session_date: '2026-12-29', previous_date: '2026-12-28', change: 106.48, change_pct: 0.12, without_close: [],
    items: [item('ITUB4', 'stock', 144.75, 1.92), item('IVVB11', 'etf', 28, 0.48), item('AAPL34', 'bdr', 25.74, 0.91), item('BOVA11', 'etf', 6.53, 0.21),
      item('KNCR11', 'fii', 3.75, 0.06), item('HGLG11', 'fii', -15.48, -0.28), item('WEGE3', 'stock', -33.05, -0.62), item('PETR4', 'stock', -53.76, -1.14)],
  },
  year: {
    year: 2026, start_date: '2025-12-31', first_month: '2026-01', previous_value: 59700, contributions: 18000, earned: 10204.14, income: 1534, value: 86370.14,
    income_has_gross: false, has_informed_positions: false, is_estimated: false, cdi: { earned: 11048, difference: -843.86, until: '2026-12-29' },
  },
  upcoming: [
    falls('KNCR11', 'fii', 'fii_income', '2027-01-14', 63), falls('HGLG11', 'fii', 'fii_income', '2027-01-15', 38.5),
    falls('LCI-1', 'fixed_income', 'maturity', '2027-01-22', 8690.12, { name: 'LCI Banco Litoral' }), falls('ITUB4', 'stock', 'jcp', '2027-01-29', 29.29, { tax: 'deducted' }),
    falls('CDB-1', 'fixed_income', 'maturity', '2027-06-14', 13900, { name: 'CDB Banco Serrano' }),
  ],
  projections: [
    projection(1, '2027-02-01', { lower: 84200, middle: 86960, upper: 89280, lower_pct: -2.5, middle_pct: 0.7, upper_pct: 3.4 }),
    projection(3, '2027-04-05', { lower: 82490, middle: 88090, upper: 92410, lower_pct: -4.5, middle_pct: 2, upper_pct: 7 }),
  ],
}

const small = [null, null, 680, 685, 691, 1199, 1210, 5134, 5175, 6413, 10791, 13297.54]
/** Um ETF, renda fixa e um fundo; quase tudo entrou nos dois últimos meses. */
export const smallWealth: Wealth = {
  ...wealth,
  total: 13297.54,
  started_on: '2026-03-10',
  classes: [row('fixed_income', 10200, '2026-12-29', 7), { ...row('fund', 1997.54, '2026-12-28') }, row('etf', 1100, '2026-12-29')],
  incomplete: [{ key: 'CDB-9', name: 'CDB Vale Verde', asset_class: 'fixed_income', reason: 'no_rate', invested: 900 }],
  months: months(small, [null, null, 2, 5, 6, 8, 11, 24, 41, 38, -22, 221], [null, null, 678, 678, 678, 1178, 1178, 5078, 5078, 6278, 10678, 12963.54]),
  day: { ...wealth.day!, change: 6.83, change_pct: 0.05, items: [item('BOVA11', 'etf', 6.83, 0.62)] },
  year: { ...wealth.year!, start_date: '2026-03-10', first_month: '2026-03', previous_value: 0, contributions: 12963.54, earned: 334, income: 0, value: 13297.54, cdi: { earned: 351, difference: -17, until: '2026-12-29' } },
  upcoming: [
    falls('LCI-1', 'fixed_income', 'maturity', '2027-01-25', 1889, { name: 'LCI Banco Litoral' }), falls('CDB-1', 'fixed_income', 'maturity', '2027-08-18', 1690, { name: 'CDB Banco Serrano' }),
    falls('CDB-9', 'fixed_income', 'maturity', '2027-09-14', 900, { name: 'CDB Vale Verde', basis: 'current_value', tax: 'unknown' }),
  ],
  projections: [
    projection(1, '2027-02-01', { lower: 13180, middle: 13360, upper: 13560, lower_pct: -0.9, middle_pct: 0.5, upper_pct: 2 }, { covered_pct: 85, left_out: wealth.projections[0]!.left_out.slice(0, 1) }),
    projection(3, '2027-04-05', { lower: 13102, middle: 13486, upper: 13869, lower_pct: -1.5, middle_pct: 1.4, upper_pct: 4.3 }, { covered_pct: 85, left_out: wealth.projections[0]!.left_out.slice(0, 1) }),
  ],
}

export const emptyWealth: Wealth = {
  ...wealth, total: 0, invested: 0, result: null, result_pct: null, value_date: null, oldest_value_date: null, classes: [], started_on: null, day: null, year: null, upcoming: [], projections: [],
  months: Array.from({ length: 12 }, (_, i) => ({ exists: false, month: month(i), until: until(i) })),
}

const notice = (key: string, value: Partial<Notice>): Notice => ({
  key: `${value.kind}:${key}`, kind: 'risk_change', importance: 'medium', date: '2026-12-29', event_date: null, asset_class: 'stock', symbol: null, label: key, title: '', detail: [],
  source_name: null, target: { screen: 'asset' }, is_read: false, ...value,
})
export const ORDER_ID = '55555555-5555-4555-8555-555555555555'
export const notices: Notice[] = [
  notice('WEGE3', { kind: 'order_answer', importance: 'high', symbol: 'WEGE3', title: 'Você executou a ordem de WEGE3?', detail: ['Compra de ', { units: 20 }, ' WEGE3 por até R$ 43,80, preparada em 28/12. ', 'Sua carteira só muda depois que você responder.'], target: { screen: 'order', order_id: ORDER_ID, portfolio_id: PORTFOLIO_ID } }),
  notice('22/01', { kind: 'maturity', asset_class: 'fixed_income', event_date: '2027-01-22', title: 'LCI Banco Litoral vence em 23 dias', detail: ['Cerca de ', { money: 8690.12 }, ' voltam para a sua conta, sem imposto de renda.'], target: { screen: 'fixed_income', symbol: 'LCI-1', portfolio_id: PORTFOLIO_ID } }),
  notice('KNCR11', { kind: 'payout_announced', asset_class: 'fii', symbol: 'KNCR11', event_date: '2027-01-14', title: 'KNCR11 anunciou rendimento', detail: ['Você deve receber ', { money: 63 }, ' em 14/01.'], target: { screen: 'payouts', portfolio_id: PORTFOLIO_ID } }),
  notice('PETR4', { kind: 'risk_change', importance: 'low', symbol: 'PETR4', title: 'PETR4 está oscilando mais que o normal', detail: ['PETR4 é 26% do que você aplicou na bolsa; o preço varia cerca de 2,6% por dia, e o costume é 1,7%.'], target: { screen: 'asset', symbol: 'PETR4' } }),
  notice('PETR4', { kind: 'news', importance: 'low', symbol: 'PETR4', title: 'Petróleo cai com previsão de oferta maior em 2027', source_name: 'Diário do Mercado', target: { screen: 'external', symbol: 'PETR4', url: 'https://example.com/petroleo' } }),
]
const missingRate = notice('Taxa', { kind: 'missing_rate', asset_class: 'fixed_income', title: 'Falta a taxa de 2 papéis', detail: ['CDB Vale Verde e LIG Banco Serrano contam pelo valor aplicado até você informar.'], target: { screen: 'fixed_income', portfolio_id: PORTFOLIO_ID } })

export function bell(items: Notice[], seeNow: string[]) {
  return { items, see_now: seeNow, unread_count: items.filter(one => !one.is_read).length, omitted_count: 0, read_rule_changes: [] }
}
export const fullBell = bell(notices, ['order_answer:WEGE3', 'maturity:22/01', 'risk_change:PETR4'])
export const smallBell = bell([notices[1]!, missingRate], ['maturity:22/01', 'missing_rate:Taxa'])

const PORTFOLIO_ITEM = { id: PORTFOLIO_ID, name: 'Longo prazo', kind: 'real', created_at: '2026-01-01T00:00:00Z' }

/** Liga as rotas do Início. `/summary` vai sem pendência. */
export function withHome(api: FakeApi, answer: unknown = wealth, notifications: unknown = fullBell) {
  Object.assign(api.answers, {
    'GET /portfolios': [PORTFOLIO_ITEM],
    [`GET ${PORTFOLIO}/wealth`]: answer,
    [`GET ${PORTFOLIO}/summary`]: { ...summary, session_date: '2026-12-29', last_transaction_date: '2026-12-10' },
    'GET /notifications': notifications,
    'GET /freshness': [],
    'GET /market/indexes': { session_date: '2026-12-29', ibovespa: { change_pct: 0.21 }, dollar: { change_pct: -0.35 } },
  })
}
