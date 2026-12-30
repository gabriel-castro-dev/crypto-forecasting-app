import type { FakeApi } from './fixtures'
import { PORTFOLIO, summary, withPortfolio } from './portfolio-data'

/** Os dados dos mockups `noticias` (docs/design/mockups/v5/noticias): papéis, jornais e números inventados. */
type Label = [id: string, name: string]
let nextId = 100
const at = (day: string, time: string) => new Date(`${day}T${time}:00-03:00`).toISOString()

export const news = (title: string, source_name: string, published_at: string, over: object = {}) => {
  const id = nextId++
  return { id, kind: 'news', filing_type: null, title, source_name, url: `https://jornal.exemplo/${id}`, published_at, time_known: true, topic: 'companies', label: null, symbols: [], ...over }
}
const labelled = (topic: string, [id, name]: Label, title: string, source: string, published: string) => news(title, source, published, { topic, label: { id, name } })

export const cited = [
  news('Petrobras: venda de participação em campo terrestre', 'CVM', at('2026-12-29', '19:40'), { kind: 'filing', filing_type: 'material_fact', topic: null, symbols: ['PETR4'] }),
  news('Corretora Horizonte espera mais de PETR4', 'Correio Financeiro', at('2026-12-29', '18:00'), { topic: 'analysts', symbols: ['PETR4'] }),
  news('HGLG11 aluga galpão em Minas e reduz o espaço vazio', 'Correio Financeiro', at('2026-12-29', '16:12'), { symbols: ['HGLG11'] }),
  news('WEG amplia fábrica de motores em Santa Catarina', 'Gazeta Industrial', at('2026-12-28', '10:05'), { symbols: ['WEGE3'] }),
  news('Itaú anuncia pagamento de juros sobre capital próprio', 'CVM', at('2026-12-28', '00:00'), { kind: 'filing', filing_type: 'notice', time_known: false, topic: null, symbols: ['ITUB4'] }),
]
export const economy = [
  labelled('world', ['war', 'Guerra'], 'Ataque a navios no Mar Vermelho encarece o frete mundial', 'Agência Litoral', at('2026-12-29', '22:15')),
  labelled('economy', ['rates', 'Juros'], 'Mercado espera corte de juros só no segundo trimestre', 'Diário do Mercado', at('2026-12-29', '21:40')),
  labelled('market_close', ['exchange', 'Bolsa'], 'Ibovespa fecha em leve alta, puxado por bancos', 'Correio Financeiro', at('2026-12-29', '18:20')),
  labelled('world', ['oil', 'Petróleo'], 'Petróleo cai com previsão de oferta maior em 2027', 'Diário do Mercado', at('2026-12-29', '18:05')),
  labelled('economy', ['dollar', 'Dólar'], 'Dólar recua com menos procura no fim do ano', 'Correio Financeiro', at('2026-12-29', '17:22')),
  labelled('world', ['usa', 'EUA'], 'Banco central dos EUA indica pausa nos juros em janeiro', 'Agência Litoral', at('2026-12-29', '16:48')),
  labelled('economy', ['inflation', 'Inflação'], 'Prévia da inflação de dezembro fica em 0,38%', 'Gazeta Industrial', at('2026-12-29', '09:15')),
]
export const opinions = [
  news('Corretora Horizonte vê o Ibovespa em 160 mil pontos no fim de 2027', 'Correio Financeiro', at('2026-12-29', '15:00'), { topic: 'analysts' }),
  news('Casas de análise divergem sobre o preço do minério de ferro', 'Gazeta Industrial', at('2026-12-29', '12:00'), { topic: 'analysts' }),
  news('Bancos devem crescer menos em 2027, dizem analistas', 'Diário do Mercado', at('2026-12-28', '14:00'), { topic: 'analysts' }),
]
const tax = [news('Receita explica a nova regra para <b>dividendos</b>', 'Agência Litoral', at('2026-12-27', '11:00'), { topic: 'tax' })]
const payoutNews = [news('Petrobras aprova R$ 1 bilhão em dividendos', 'Diário do Mercado', at('2026-12-29', '20:10'), { topic: 'payouts', symbols: ['PETR4'] })]

export const page = (items: object[], over = {}) => ({ items, updated_at: at('2026-12-30', '02:40'), sources: ['Correio Financeiro'], next_before: null, ...over })

const mover = (symbol: string, name: string, change_pct: number) => ({ symbol, name, asset_class: 'stock', close: 10, change_pct })
const held = (symbol: string, asset_class: string, change: number, change_pct: number) => ({ symbol, name: symbol, asset_class, change, change_pct })
export const portfolioDay = {
  session_date: '2026-12-29', previous_date: '2026-12-28', change: 106.48, change_pct: 0.26, without_close: [],
  items: [held('ITUB4', 'stock', 144.75, 1.92), held('AAPL34', 'bdr', 25.74, 0.91), held('IVVB11', 'etf', 28, 0.48), held('HGLG11', 'fii', -15.48, -0.28), held('WEGE3', 'stock', -33.05, -0.62), held('PETR4', 'stock', -53.76, -1.14)],
}
export const numbers = {
  session_date: '2026-12-29', ibovespa: { points: 144310, change_pct: 0.21 }, dollar: { rate: 5.41, change_pct: -0.35 },
  gainers: [mover('MGLU3', 'Magazine Luiza', 5.29), mover('CSNA3', 'CSN', 3.84), mover('BRKM5', 'Braskem', 3.1), mover('COGN3', 'Cogna', 2.76)],
  losers: [mover('CVCB3', 'CVC', -4.12), mover('RENT3', 'Localiza', -3.05), mover('VAMO3', 'Vamos', -2.48), mover('RAIL3', 'Rumo', -1.97)],
  portfolio: portfolioDay as object | null,
}
export const session = {
  status: 'complete', closed_session: '2026-12-29', headlines: [] as object[], numbers,
  today: { date: '2026-12-30', has_session: true, closed_reason: null as string | null, next_opening: '2026-12-30T13:00:00Z' },
}

const payout = (symbol: string, name: string, asset_class: string, kind: string, gross_per_unit: number, record_date: string, payment_date: string | null, over = {}) => ({
  symbol, name, asset_class, kind, gross_per_unit, net_per_unit: gross_per_unit, record_date, payment_date, announced_on: '2026-12-28', is_held: false, you_receive: null, tax_status: 'exempt', ...over,
})
export const mine = [
  payout('KNCR11', 'Kinea Rendimentos', 'fii', 'fii_income', 1.05, '2026-12-30', '2027-01-14', { is_held: true, you_receive: 63 }),
  payout('HGLG11', 'Pátria Log', 'fii', 'fii_income', 1.1, '2026-12-30', '2027-01-15', { is_held: true, you_receive: 38.5 }),
  payout('ITUB4', 'Itaú Unibanco', 'stock', 'jcp', 0.1775, '2026-12-30', '2027-01-29', { is_held: true, you_receive: 29.29, net_per_unit: 0.1464, tax_status: 'estimated' }),
]
export const others = [
  payout('VALE3', 'Vale', 'stock', 'dividend', 1.842, '2027-01-05', '2027-01-18'),
  payout('TAEE11', 'Taesa', 'stock', 'dividend', 0.6215, '2027-01-07', '2027-01-22'),
  payout('BBAS3', 'Banco do Brasil', 'stock', 'jcp', 0.335, '2027-01-12', '2027-02-26'),
  payout('MXRF11', 'Maxi Renda', 'fii', 'fii_income', 0.1, '2026-12-30', '2027-01-15'),
  payout('CMIG4', 'Cemig', 'stock', 'jcp', 0.119, '2026-12-23', null),
]

const effect = ([id, name]: Label, symbols: string[], papers: string[] = []) => ({ label: { id, name }, symbols, papers })
export const effects = {
  has_fixed_income: true,
  effects: [
    effect(['rates', 'Juros'], [], ['CDB Banco Serrano', 'LCI Banco Litoral']), effect(['oil', 'Petróleo'], ['PETR4']), effect(['inflation', 'Inflação'], [], ['Tesouro IPCA+ 2035']),
    effect(['dollar', 'Dólar'], ['AAPL34', 'IVVB11']), effect(['usa', 'EUA'], ['IVVB11']),
  ],
}

const position = summary.positions[0]!
const IVVB11 = { ...position, symbol: 'IVVB11', name: 'iShares S&P 500', asset_class: 'etf' }

/** Manchetes, por assunto, como a API responde a `?topic=`. */
export function withTopics(api: FakeApi, byTopic: Record<string, object[]>, over = {}) {
  api.answers['GET /news'] = (_route: unknown, url: URL) => page(byTopic[url.searchParams.getAll('topic')[0]!] ?? [], over)
}

/** Tela Notícias completa, com carteira. */
export function withMarketNews(api: FakeApi) {
  withPortfolio(api)
  withTopics(api, { economy, analysts: opinions, tax, payouts: payoutNews })
  Object.assign(api.answers, {
    [`GET ${PORTFOLIO}/summary`]: { ...summary, positions: [...summary.positions, IVVB11] },
    'GET /market/session': session,
    [`GET ${PORTFOLIO}/news`]: page(cited),
    [`GET ${PORTFOLIO}/news-labels`]: effects,
    'GET /market/payouts': (_route: unknown, url: URL) => {
      const owner = url.searchParams.get('owner')
      const items = owner === 'mine' ? mine : others
      return { items, total: items.length }
    },
  })
}

/** Um ETF, renda fixa e fundos: nenhuma manchete cita os papéis. */
export function withSmallPortfolio(api: FakeApi) {
  withMarketNews(api)
  const BOVA11 = { ...position, symbol: 'BOVA11', name: 'iShares Ibovespa', asset_class: 'etf' }
  Object.assign(api.answers, {
    [`GET ${PORTFOLIO}/summary`]: { ...summary, positions: [BOVA11] },
    'GET /market/session': { ...session, numbers: { ...numbers, portfolio: { ...portfolioDay, change: 6.83, change_pct: 0.21, items: [held('BOVA11', 'etf', 6.83, 0.21)] } } },
    [`GET ${PORTFOLIO}/news`]: page([]),
    [`GET ${PORTFOLIO}/news-labels`]: { has_fixed_income: true, effects: [effect(['rates', 'Juros'], [], ['CDB A', 'LCI B']), effect(['exchange', 'Bolsa'], ['BOVA11'])] },
    'GET /market/payouts': (_route: unknown, url: URL) => (url.searchParams.get('owner') === 'mine' ? { items: [], total: 0 } : { items: others, total: others.length }),
  })
}

/** Feriado: os números são do último pregão. */
export const holiday = {
  ...session, closed_session: '2026-12-30',
  numbers: {
    ...numbers, session_date: '2026-12-30', ibovespa: { points: 144988, change_pct: 0.47 }, dollar: { rate: 5.42, change_pct: 0.18 },
    gainers: [mover('PRIO3', 'Prio', 4.37), mover('CVCB3', 'CVC', 3.52), mover('VAMO3', 'Vamos', 2.95), mover('CSNA3', 'CSN', 2.41)],
    losers: [mover('MGLU3', 'Magazine Luiza', -3.68), mover('COGN3', 'Cogna', -2.27), mover('HAPV3', 'Hapvida', -1.96), mover('BRKM5', 'Braskem', -1.54)],
    portfolio: { ...portfolioDay, session_date: '2026-12-30', change: 201.31, change_pct: 0.49, items: [held('WEGE3', 'stock', 72, 1.36), held('PETR4', 'stock', 43, 0.92), held('ITUB4', 'stock', 64, 0.84), held('BOVA11', 'etf', 26, 0.47), held('HGLG11', 'fii', 17, 0.31), held('AAPL34', 'bdr', -16, -0.58)] },
  },
  today: { date: '2027-01-01', has_session: false, closed_reason: 'Feriado de Ano-Novo', next_opening: '2027-01-04T13:00:00Z' },
}
