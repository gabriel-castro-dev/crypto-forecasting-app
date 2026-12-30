import type { FakeApi } from './fixtures'

/** Dados de mercado para as telas Descobrir, Ativo e Placar. O pregão mais recente é 29/12/2026. */
export const NOW = new Date('2026-12-30T12:00:00Z')
const LAST = Date.parse('2026-12-29T00:00:00Z')
const DAY = 86_400_000

function sessions(count: number, weekends: boolean): string[] {
  const days: string[] = []
  for (let time = LAST; days.length < count; time -= DAY) {
    if (weekends || ![0, 6].includes(new Date(time).getUTCDay())) days.push(new Date(time).toISOString().slice(0, 10))
  }
  return days
}

/** Barras em onda, da mais nova para a mais antiga, terminando em `close`. */
function bars(close: number, count: number, weekends = false) {
  return sessions(count, weekends).map((trade_date, i) => {
    const at = (n: number) => close * (1 + 0.09 * Math.sin(n / 31) + 0.012 * Math.sin(n * 2.3) - n * 0.0004)
    const [open, end] = [at(i + 1), at(i)]
    return { trade_date, open, close: end, high: Math.max(open, end) * 1.008, low: Math.min(open, end) * 0.992, adj_close: end, volume: 1_000_000, source: 'teste' }
  })
}
type Bars = ReturnType<typeof bars>

const byPeriod = (rows: Bars) => (_route: unknown, url: URL) => {
  const [start, end] = [url.searchParams.get('start') ?? '', url.searchParams.get('end') ?? '9999']
  return rows.filter(row => row.trade_date >= start && row.trade_date <= end).slice(0, Number(url.searchParams.get('limit') ?? 252))
}

function indicators(rows: Bars, beta_reference: string) {
  const mean = (i: number, size: number) => (i + size > rows.length ? null : rows.slice(i, i + size).reduce((sum, row) => sum + row.close, 0) / size)
  const history = rows.slice(0, 800).map((row, i) => ({ trade_date: row.trade_date, sma_20: mean(i, 20), sma_50: mean(i, 50), sma_200: mean(i, 200), rsi_14: 50 + 22 * Math.sin(i / 9) }))
  return { ...history[0], deviation_sma_200_pct: 9.2, macd: 0.38, macd_signal: 0.31, macd_histogram: 0.07, volatility_pct: 20.6, volatility_level: 'low', beta: 0.84, beta_reference, max_drawdown_12m_pct: -14.9, volume_ratio: 1.1, history }
}

export function forecast(is_fallback: boolean) {
  const terms = [[5, 37.1, 38.46, 39.8, '2027-01-06'], [21, 35.9, 38.61, 41.2, '2027-01-29'], [63, 33.6, 39.02, 44.1, '2027-04-01']]
  return terms.map(([horizon_sessions, lower, median, upper, target_date]) => ({
    horizon_sessions, lower, median, upper, target_date, is_fallback, reference_price: 38.42, reference_date: '2026-12-29', volatility: 20.6, usual_volatility: 21,
    volatility_level: 'low', volatility_is_fallback: true, relative_percentile: null, model_version: '20261229-teste',
  }))
}

const listed = (symbol: string, name: string, asset_class: string, close: number, change_pct: number, volatility_level: string, financial_volume: number) => ({
  market: asset_class === 'crypto' ? 'crypto' : 'b3', symbol, name, asset_class, close, change_pct, volatility_level, financial_volume, trade_date: '2026-12-29',
})
const ITUB = listed('ITUB4', 'Itaú Unibanco', 'stock', 38.42, 1.12, 'low', 864e6)
const ETH = listed('ETHUSDT', 'ETHUSDT', 'crypto', 2964.18, -0.72, 'high', 14.6e9)
const B3 = [
  listed('PETR4', 'Petrobras', 'stock', 31.06, -2.14, 'medium', 1.42e9), listed('VALE3', 'Vale', 'stock', 58.73, 0.86, 'medium', 1.18e9), ITUB,
  listed('BOVA11', 'iShares Ibovespa', 'etf', 141.9, 0.58, 'low', 731e6), listed('MGLU3', 'Magazine Luiza', 'stock', 6.37, 5.29, 'high', 402e6), listed('HGLG11', 'Pátria Log', 'fii', 162.3, 0.21, 'low', 18.6e6),
  ...Array.from({ length: 24 }, (_, i) => listed(`TEST${i + 1}`, `Empresa de teste ${i + 1}`, 'stock', 10 + i, 0.1 * i, 'medium', 9e6 - i * 1e5)),
]
const CRYPTO = [listed('BTCUSDT', 'BTCUSDT', 'crypto', 88_412.5, 1.36, 'high', 28.1e9), ETH, listed('PEPEUSDT', 'PEPEUSDT', 'crypto', 0.00001234, 0, 'very_high', 3.9e8)]

const hits = (won: number, total: number, count: number) => ({ hits: won, total, historical: 0, sessions: count, is_conclusive: count >= 20, from: '2026-07-01', to: '2026-12-29' })
export const SCORECARD = {
  market: 'b3', expected_rate: 0.8, ...hits(3410, 4350, 90),
  horizons: [{ horizon_sessions: 5, ...hits(1823, 2250, 90) }, { horizon_sessions: 21, ...hits(1271, 1650, 60) }, { horizon_sessions: 63, ...hits(316, 450, 6) }],
  latest: [
    { symbol: 'VALE3', horizon_sessions: 21, reference_date: '2026-11-27', target_date: '2026-12-29', lower: 54.1, upper: 61.3, final_price: 58.73, hit: true, is_fallback: false },
    { symbol: 'MGLU3', horizon_sessions: 21, reference_date: '2026-11-27', target_date: '2026-12-29', lower: 5.1, upper: 6.2, final_price: 6.37, hit: false, is_fallback: true },
  ],
}

const payout = (kind: string, status: string, gross_per_unit: number, net_per_unit: number | null, record_date: string, payment_date: string | null) => ({
  kind, status, gross_per_unit, net_per_unit, tax_status: net_per_unit === null ? 'unknown' : 'estimated', record_date, payment_date, source: 'teste',
})

const PORTFOLIO = '22222222-2222-4222-8222-222222222222'

export function withMarketData(api: FakeApi) {
  const [itub, eth] = [bars(38.42, 1300), bars(2964.18, 1900, true)]
  const detail = (item: typeof ITUB, last_bar: unknown) => ({ ...item, currency: item.market === 'b3' ? 'BRL' : 'USDT', forecast_enabled: true, last_bar })
  Object.assign(api.answers, {
    'GET /assets/lists': (_route: unknown, url: URL) => {
      const get = (name: string) => url.searchParams.get(name)
      const sign = get('list') === 'gainers' ? 1 : -1
      let rows = (get('market') === 'crypto' ? CRYPTO : B3).filter(item => !get('class') || item.asset_class === get('class'))
      if (get('list') !== 'most_traded') rows = rows.filter(item => item.change_pct * sign > 0).sort((a, b) => (b.change_pct - a.change_pct) * sign)
      const offset = Number(get('offset'))
      return { total: rows.length, items: rows.slice(offset, offset + Number(get('limit'))) }
    },
    'GET /assets/b3/ITUB4': detail(ITUB, itub[0]),
    'GET /assets/b3/ITUB4/bars': byPeriod(itub),
    'GET /assets/b3/ITUB4/indicators': indicators(itub, 'IBOV'),
    'GET /assets/b3/ITUB4/forecast': forecast(true),
    'GET /assets/b3/ITUB4/signals': [
      { kind: 'above_range', reason_values: { lower: 36.2, upper: 37.8, reference_price: 37, price: 38.42 }, date: '2026-12-29', horizon_sessions: 5, is_fallback: true },
      { kind: 'risk_up', reason_values: { volatility: 27.4, usual_volatility: 20.6 }, date: '2026-12-29', horizon_sessions: 21, is_fallback: true },
    ],
    'GET /assets/b3/ITUB4/events': {
      gross_per_unit_12m: 1.92, yield_12m_pct: 5,
      events: [payout('jcp', 'announced', 0.1775, 0.1464, '2026-12-30', '2027-01-29'), payout('dividend', 'paid', 0.842, 0.842, '2026-11-18', '2026-12-04'), payout('other', 'announced', 0.3, null, '2026-08-31', null)],
    },
    'GET /assets/crypto/ETHUSDT': detail(ETH, eth[0]),
    'GET /assets/crypto/ETHUSDT/bars': byPeriod(eth),
    'GET /assets/crypto/ETHUSDT/indicators': indicators(eth, 'BTCUSDT'),
    'GET /forecasts': (_route: unknown, url: URL) => (url.searchParams.get('symbol') === 'ETHUSDT'
      ? [1, 2, 3, 4, 5, 6, 7].map(day => ({
          symbol: 'ETHUSDT', model_version: '20261230-teste', model_type: 'drift', run_at: '2026-12-30T00:15:00Z', target_time: new Date(LAST + day * DAY).toISOString(),
          horizon_days: day, predicted_close: 2964 + day, predicted_log_return: 0.0003 * day, pred_lower: 2964 - 90 * Math.sqrt(day), pred_upper: 2964 + 95 * Math.sqrt(day), is_fallback: true,
        }))
      : []),
    'GET /forecasts/scorecard': SCORECARD,
    'GET /freshness': [],
    'GET /portfolios': [{ id: PORTFOLIO, name: 'Minha carteira', kind: 'real', created_at: '2026-12-01T00:00:00Z' }],
    [`GET /portfolios/${PORTFOLIO}/summary`]: {
      total: 38_800, invested: 33_000, day_change: 120, day_change_pct: 0.3, session_date: '2026-12-29', last_transaction_date: '2026-12-02', unpriced_count: 0, year: null, open_issues: { unrecognized: [], differences: [] },
      positions: [{ market: 'b3', symbol: 'ITUB4', name: 'Itaú Unibanco', asset_class: 'stock', quantity: 200, average_price: 31.8, invested: 6360, price: 38.42, price_date: '2026-12-29', value: 7684, weight_pct: 19.8, day_change_pct: 1.12, day_contribution: 85, result: 1324, result_pct: 20.8, has_missing_history: false }],
    },
  })
}
