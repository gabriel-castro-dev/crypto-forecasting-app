import type { Fund, FixedIncome, Funds, Paper, PaperMovement, Performance, Risk, Summary } from '../../app/types/portfolio'
import type { FakeApi } from './fixtures'
import { day, PORTFOLIO, PORTFOLIO_ID, signals } from './portfolio-data'
import { quietSales } from './sales-data'

/** Carteira dos desenhos aprovados da v5 (docs/design/mockups/v5/final). Tudo inventado. */
const money = (value: number) => Math.round(value * 100) / 100
const year = new Date().getFullYear()
const YESTERDAY = day(-1)

const paper = (code: string, name: string, over: Partial<Paper>): Paper => ({
  id: `aaaaaaaa-0000-4000-8000-${code.padEnd(12, '0').slice(0, 12).replace(/[^0-9a-f]/gi, '1').toLowerCase()}`,
  code, name, kind: 'cdb', issuer: name.split(' ').slice(1).join(' '), indexer: null, rate: null, maturity_date: null, is_matured: false,
  quantity: 1000, value: 0, value_date: YESTERDAY, basis: 'estimated', ...over,
})
const rated = (invested: number, value: number, inferred: number, over: Partial<Paper> = {}): Partial<Paper> => ({
  invested, value, gain: money(value - invested), gain_pct: (value / invested - 1) * 100, inferred_rate: inferred, observed_cdi_pct: inferred, rate_source: 'report', ...over,
})
const unrated = (invested: number, over: Partial<Paper> = {}): Partial<Paper> => ({ invested, value: invested, basis: 'cost', cost_reason: 'rate_unknown', gain: null, gain_pct: null, ...over })
const taxed = (tax: number, value: number) => ({ iof: 0, income_tax: tax, net_value: money(value - tax) })

export const CDB = paper('CDB1259EXEMPLO', 'CDB Banco Serrano', rated(11000, 13486.2, 110, { maturity_date: '2027-06-14', tax: taxed(435.09, 13486.2) }))
export const LCI = paper('LCI2601EXEMPLO', 'LCI Banco Litoral', rated(8000, 8641.77, 94, { kind: 'lci', maturity_date: day(23), tax: taxed(0, 8641.77) }))
const IPCA = paper('TESOURO IPCA+ 2035', 'Tesouro IPCA+ 2035', { kind: 'treasury', issuer: null, indexer: 'ipca', invested: 5600, value: 6248.9, gain: 648.9, gain_pct: 11.59, basis: 'reported', maturity_date: '2035-05-15', tax: taxed(97.34, 6248.9) })
export const LIG = paper('LIG2803EXEMPLO', 'LIG Banco Serrano', unrated(5000, { kind: 'lig', maturity_date: '2028-03-10' }))

const fixedIncomeOf = (papers: Paper[]): FixedIncome => ({
  papers, missing_history: [],
  totals: { value: 0, invested: 0, gain: 0, estimated_tax: 0, at_cost: 0, at_cost_count: 0 },
})
export const fixedIncome = fixedIncomeOf([CDB, LCI, IPCA, LIG])

export const movements: PaperMovement[] = [
  { id: 'm2', code: LCI.code, name: LCI.name, kind: 'application', movement_date: day(-342), quantity: 8000, amount: 8000, source: 'b3_movements' },
  { id: 'm1', code: CDB.code, name: CDB.name, kind: 'application', movement_date: '2025-06-14', quantity: 11000, amount: 11000, source: 'b3_movements' },
  { id: 'm0', code: LIG.code, name: LIG.name, kind: 'application', movement_date: day(-90), quantity: 5000, amount: 5000, source: 'manual' },
]

const fund = (name: string, units: number, quota: number, invested: number, gross: number, valueDate: string, over: Partial<Fund> = {}): Fund => ({
  key: name, name: `${name.toUpperCase()} FIF RESPONSABILIDADE LIMITADA`, statement_name: name, cnpj: '00000000000101', tax_rule: 'long_term', units, quota, quota_source: 'cvm', value_date: valueDate,
  value_basis: 'reported', invested, gross, income_tax: money(Math.max(0, gross - invested) * 0.175), iof: 0, net: money(gross - Math.max(0, gross - invested) * 0.175), tax_source: 'estimated',
  result: money(gross - invested), result_pct: (gross / invested - 1) * 100, has_missing_history: false, candidates: [],
  movements: [{ id: `f-${name.length}`, fund_name: name, kind: 'application', trade_date: day(-200), gross: invested, iof: 0, income_tax: 0, source: 'statement' }], ...over,
})
const fundsOf = (list: Fund[]): Funds => ({ totals: { gross: 0 }, funds: list })
export const funds = fundsOf([
  fund('Litoral Crédito Privado', 3812.407, 1.7483, 6000, 6665.27, YESTERDAY),
  fund('Serra Azul Multimercado', 2105.118, 2.4139, 5200, 5081.56, day(-2)),
])

type Row = [symbol: string, name: string, assetClass: string, quantity: number, price: number, invested: number, change: number]
function summaryOf(rows: Row[], over: Partial<Summary> = {}): Summary {
  const total = rows.reduce((sum, row) => sum + row[3] * row[4], 0)
  const positions = rows.map(([symbol, name, asset_class, quantity, price, invested, change]) => {
    const value = money(quantity * price)
    return {
      market: 'b3', symbol, name, asset_class, quantity, price, price_date: YESTERDAY, average_price: invested / quantity, invested, value, weight_pct: value / total * 100,
      day_change_pct: change, day_contribution: money(value - value / (1 + change / 100)), result: money(value - invested), result_pct: (value / invested - 1) * 100, has_missing_history: false,
    }
  }) as Summary['positions']
  return {
    total: money(total), invested: rows.reduce((sum, row) => sum + row[5], 0), day_change: money(positions.reduce((sum, row) => sum + (row.day_contribution ?? 0), 0)), day_change_pct: 0.3,
    session_date: YESTERDAY, last_transaction_date: day(-20), unpriced_count: 0, positions, year: null, awaiting_prices: [], has_sales: true,
    open_issues: { unrecognized: [], differences: [], missing_splits: [] }, ...over,
  }
}
const ROWS: Row[] = [
  ['ITUB4', 'Itaú Unibanco', 'stock', 200, 38.42, 4980, 1.92],
  ['WEGE3', 'WEG', 'stock', 120, 44.15, 4344, -0.62],
  ['PETR4', 'Petrobras', 'stock', 150, 31.08, 5208, -1.14],
  ['KNCR11', 'Kinea Rendimentos', 'fii', 60, 104.3, 5994, 0.06],
  ['HGLG11', 'Pátria Log', 'fii', 35, 157.48, 5673.5, -0.28],
  ['IVVB11', 'S&P 500 em reais', 'etf', 14, 418.6, 4636.8, 0.48],
  ['BOVA11', 'Ibovespa', 'etf', 22, 141.72, 2635.6, 0.21],
  ['AAPL34', 'Apple', 'bdr', 40, 71.36, 2216, 0.91],
]
export const exchange = summaryOf(ROWS)

/** O mesmo, com BOVA11 ainda sem preço. */
export const withoutPrice: Summary = {
  ...summaryOf(ROWS.filter(row => row[0] !== 'BOVA11')),
  unpriced_count: 1,
}
withoutPrice.positions.push({ ...exchange.positions.find(row => row.symbol === 'BOVA11')!, price: null, price_date: null, value: null, weight_pct: null, day_change_pct: null, day_contribution: null, result: null, result_pct: null })

const income = (symbol: string, kind: string, net: number, date: string, gross = net, paid = false) => ({
  symbol, name: symbol, kind, status: paid ? 'paid' : 'announced', quantity: 60, gross_amount: gross, net_amount: net, tax_status: paid ? 'reported' : gross === net ? 'exempt' : 'estimated',
  record_date: paid ? null : day(0), payment_date: date,
})
const MONTHS = [104, 101, 187, 101, 142, 101, 101, 214, 101, 101, 118, 163]
export const payouts = {
  has_announcements: true, upcoming_30d: { amount: 130.79, has_unknown_tax: false }, upcoming_30d_until: day(30),
  upcoming: [income('KNCR11', 'fii_income', 63, day(15)), income('HGLG11', 'fii_income', 38.5, day(16)), income('ITUB4', 'jcp', 29.29, day(30), 35.5)],
  received: [income('HGLG11', 'fii_income', 38.5, day(-15), 38.5, true), income('KNCR11', 'fii_income', 62.4, day(-16), 62.4, true), income('PETR4', 'dividend', 62.1, day(-26), 62.1, true), income('WEGE3', 'jcp', 20, day(-60), 24, true)],
  received_by_month: MONTHS.map((amount, i) => ({ month: `${year}-${String(i + 1).padStart(2, '0')}`, amount, has_unknown_tax: false })),
}

export const performance: Performance = {
  period: 'ytd', start_date: `${year}-01-01`, from_position_only: false, awaiting_prices: [], left_out: [],
  points: Array.from({ length: 250 }, (_, i) => {
    const wave = Math.sin(i / 14) * 2 * Math.sin(i / 249 * Math.PI)
    return { date: new Date(Date.UTC(year, 0, 2) + i * 1.45 * 86_400_000).toISOString().slice(0, 10), portfolio_pct: i / 249 * 14.6 + wave, cdi_pct: i / 249 * 14.8, ibov_pct: i / 249 * 6.9 + wave * 2 }
  }),
  invested: 35687.9, market_value: exchange.total, realized_result: 0, income_received: 2186.4, total_result: money(exchange.total - 35687.9 + 2186.4),
}

export const risk: Risk = {
  positions_count: 8, top_position: { symbol: 'ITUB4', weight_pct: 18.6 }, top3_weight_pct: 48, equal_weight_pct: 12.5, class_weights: [],
  sector_weights: [['Índice (ETF)', 21.8], ['Bancos', 18.6], ['Papéis (FII)', 15.2], ['Galpões (FII)', 13.4], ['Máquinas', 12.8], ['Petróleo', 11.3], ['Tecnologia', 6.9]].map(([sector, weight_pct]) => ({ sector: sector as string, asset_class: null, weight_pct: weight_pct as number })),
  daily_move_pct: 0.9, daily_move_amount: 370, drop_if_ibov_minus_10_pct: -7.9, drawdown: { max_drawdown_pct: -6.1, start_date: `${year}-06-03`, end_date: `${year}-06-28`, to_recover_pct: 0 },
}

const coming = { upcoming: [{ key: LCI.code, name: LCI.name, asset_class: 'fixed_income', kind: 'maturity', date: LCI.maturity_date, amount: 8690, basis: 'estimated', tax: 'exempt' }] }

/** Liga todas as rotas da Carteira com a carteira do desenho. */
export function withHoldings(api: FakeApi) {
  Object.assign(api.answers, {
    'GET /portfolios': [{ id: PORTFOLIO_ID, name: 'Longo prazo', kind: 'real', created_at: '2026-01-01T00:00:00Z' }],
    [`GET ${PORTFOLIO}/summary`]: exchange,
    [`GET ${PORTFOLIO}/fixed-income`]: fixedIncome,
    [`GET ${PORTFOLIO}/fixed-income/movements`]: movements,
    [`GET ${PORTFOLIO}/funds`]: funds,
    [`GET ${PORTFOLIO}/wealth`]: coming,
    [`GET ${PORTFOLIO}/income`]: payouts,
    [`GET ${PORTFOLIO}/performance`]: performance,
    [`GET ${PORTFOLIO}/risk`]: risk,
    [`GET ${PORTFOLIO}/sales-tax`]: quietSales,
    [`GET ${PORTFOLIO}/signals`]: signals,
    [`GET ${PORTFOLIO}/transactions`]: [],
    'GET /freshness': [],
  })
}

/** Carteira pequena: 1 ETF, 1 fundo e 7 papéis de renda fixa, dois sem taxa. */
export const small = {
  exchange: summaryOf([['BOVA11', 'Ibovespa', 'etf', 23, 141.72, 3183.2, 0.21]]),
  funds: fundsOf([fund('Litoral Crédito Privado', 1105.332, 1.7483, 1880, 1932.46, day(-2))]),
  fixedIncome: fixedIncomeOf([
    paper('CDB01EXEMPLO', 'CDB Banco Serrano', rated(1500, 1561.2, 110, { maturity_date: '2027-08-18' })),
    paper('CDB02EXEMPLO', 'CDB Banco Aurora', rated(1200, 1229.46, 102, { maturity_date: '2028-03-03' })),
    paper('CDB03EXEMPLO', 'CDB Vale Verde', unrated(900, { maturity_date: '2028-07-20' })),
    paper('LCI01EXEMPLO', 'LCI Banco Litoral', rated(1800, 1874.35, 94, { kind: 'lci', maturity_date: day(26) })),
    paper('LCA01EXEMPLO', 'LCA Banco Litoral', rated(1000, 1021.88, 92, { kind: 'lca', maturity_date: '2027-09-14' })),
    paper('LIG01EXEMPLO', 'LIG Banco Serrano', unrated(800, { kind: 'lig', maturity_date: '2028-03-10' })),
    paper('TESOURO SELIC 2029', 'Tesouro Selic 2029', rated(700, 718.63, 100, { kind: 'treasury', issuer: null, indexer: 'selic', maturity_date: '2029-03-01' })),
  ]),
}
export function withSmallHoldings(api: FakeApi) {
  withHoldings(api)
  Object.assign(api.answers, {
    [`GET ${PORTFOLIO}/summary`]: small.exchange,
    [`GET ${PORTFOLIO}/fixed-income`]: small.fixedIncome,
    [`GET ${PORTFOLIO}/funds`]: small.funds,
  })
}
