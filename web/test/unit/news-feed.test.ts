import { describe, expect, it } from 'vitest'
import type { MarketPayout, NewsItem } from '../../app/types/news'
import type { WealthClass } from '../../app/utils/asset-class'
import { payoutLine, payoutsHeadline, byPayment } from '../../app/utils/market-payouts'
import { collectedAt, headlineDate, headlineSource, headlineWord, isRecent, labelEffects, stoppedSince, variedHeadlines } from '../../app/utils/news-feed'
import { newsTabOf, newsTabs } from '../../app/utils/news-topics'

const NOW = new Date('2026-12-30T12:00:00Z')
const item = (over: Partial<NewsItem> = {}): NewsItem => ({
  id: 1, kind: 'news', title: 'Manchete', source_name: 'Correio Financeiro', url: 'https://exemplo.com/1', published_at: '2026-12-29T19:12:00Z', time_known: true, symbols: [], ...over,
})

describe('manchete', () => {
  it('jornal, documento e data', () => {
    expect(headlineSource(item())).toBe('Correio Financeiro')
    expect(headlineSource(item({ kind: 'filing', filing_type: 'material_fact', source_name: 'CVM' }))).toBe('Fato relevante, CVM')
    expect(headlineSource(item({ kind: 'filing', filing_type: 'material_fact', title: 'Fato relevante', source_name: 'B3' }))).toBe('Documento oficial, B3')
    expect(headlineSource(item({ kind: 'filing', filing_type: 'notice', source_name: 'CVM' }))).toBe('Documento oficial, CVM')
    expect(headlineDate(item(), { now: NOW })).toBe('ontem, 16:12')
    expect(headlineDate(item({ published_at: '2026-12-28T11:10:00Z' }), { now: NOW })).toBe('28/12, 08:10')
    expect(headlineDate(item({ published_at: '2026-12-28T03:00:00Z', time_known: false }), { now: NOW })).toBe('28/12')
    expect(headlineDate(item(), { time: false, now: NOW })).toBe('ontem')
  })
  it('palavra do quadradinho', () => {
    expect(headlineWord(item({ topic: 'economy', label: { id: 'rates', name: 'Juros' } }))).toBe('Juros')
    expect(headlineWord(item({ topic: 'world' }))).toBe('Mundo')
    expect(headlineWord(item({ topic: null }))).toBe('Brasil')
  })
  it('uma de cada assunto antes de repetir, na ordem da API', () => {
    const war = (id: number) => item({ id, topic: 'world', label: { id: 'war', name: 'Guerra' } })
    const list = [war(1), war(2), war(3), item({ id: 4, topic: 'economy', label: { id: 'rates', name: 'Juros' } }), item({ id: 5, topic: 'economy' })]
    expect(variedHeadlines(list, 4).map(row => row.id)).toEqual([1, 2, 4, 5])
    expect(variedHeadlines(list, 2).map(row => row.id)).toEqual([1, 4])
    expect(variedHeadlines(list, 9)).toHaveLength(5)
  })
  it('recente, coleta parada e última coleta', () => {
    expect(isRecent(item({ published_at: '2026-12-23T12:00:00Z' }), NOW)).toBe(true)
    expect(isRecent(item({ published_at: '2026-12-23T11:59:00Z' }), NOW)).toBe(false)
    expect(stoppedSince('2026-12-29T13:00:00Z', NOW)).toBeNull()
    expect(stoppedSince('2026-12-28T23:40:00Z', NOW)).toBe('Notícias paradas desde 28/12, 20:40.')
    expect(stoppedSince(null, NOW)).toBeNull()
    expect(collectedAt('2026-12-30T05:40:00Z', NOW)).toBe('Atualizado hoje, às 02:40.')
  })
})

describe('pode mexer com', () => {
  const classes = new Map<string, WealthClass>([['PETR4', 'stock'], ['AAPL34', 'bdr'], ['IVVB11', 'etf'], ['HGLG11', 'fii'], ['KNCR11', 'fii'], ['XPML11', 'fii']])
  const effect = (symbols: string[], papers: string[] = []) => labelEffects([{ label: { id: 'x', name: 'X' }, symbols, papers }], classes).get('x')
  it('diz o papel e usa a cor dele', () => {
    expect(effect(['PETR4'])).toEqual({ text: 'Pode mexer com PETR4.', assetClass: 'stock' })
    expect(effect(['AAPL34', 'IVVB11'])).toEqual({ text: 'Pode mexer com AAPL34 e IVVB11.', assetClass: 'bdr' })
    expect(effect(['HGLG11', 'KNCR11', 'XPML11'])!.text).toBe('Pode mexer com os seus FIIs.')
    expect(effect(['AAPL34', 'IVVB11', 'PETR4'])!.text).toBe('Pode mexer com AAPL34, IVVB11 e mais 1.')
  })
  it('renda fixa vem primeiro', () => {
    expect(effect([], ['CDB A', 'CDB B'])).toEqual({ text: 'Pode mexer com a sua renda fixa.', assetClass: 'fixed_income' })
    expect(effect([], ['Tesouro IPCA+ 2035'])!.text).toBe('Pode mexer com o Tesouro IPCA+ 2035.')
    expect(effect([], ['LCI Banco Exemplo'])!.text).toBe('Pode mexer com a LCI Banco Exemplo.')
    expect(effect(['HGLG11'], ['CDB A', 'CDB B'])!.text).toBe('Pode mexer com a sua renda fixa e HGLG11.')
  })
  it('sem nada da pessoa, não diz nada', () => expect(effect([])).toBeUndefined())
})

describe('dividendos anunciados', () => {
  const payout = (over: Partial<MarketPayout> = {}): MarketPayout => ({
    symbol: 'ITUB4', name: 'Itaú', asset_class: 'stock', kind: 'jcp', gross_per_unit: 0.1775, net_per_unit: 0.1464, record_date: '2026-12-30', payment_date: '2027-01-29',
    announced_on: '2026-12-28', is_held: true, you_receive: 29.29, tax_status: 'estimated', ...over,
  })
  const nbsp = (text: string) => text.replaceAll('\u00a0', ' ')
  it('para a pessoa, o valor sem o imposto; sem ele, o bruto diz que é bruto', () => {
    expect(nbsp(payoutLine(payout(), NOW).detail)).toBe('R$ 0,1464 por ação, ter até 30/12')
    expect(nbsp(payoutLine(payout({ net_per_unit: null, tax_status: 'unknown' }), NOW).detail)).toBe('R$ 0,1775 por ação antes do imposto, ter até 30/12')
  })
  it('outras empresas: tipo, prazo e valor por ação, cota ou unit', () => {
    const line = payoutLine(payout({ symbol: 'TAEE11', kind: 'dividend', you_receive: null, is_held: false, record_date: '2027-01-07' }), NOW)
    expect(line).toMatchObject({ detail: 'Dividendo, ter até 07/01', receives: null, unit: 'por unit' })
    expect(payoutLine(payout({ asset_class: 'fii', symbol: 'MXRF11', you_receive: null }), NOW).unit).toBe('por cota')
    expect(payoutLine(payout({ you_receive: null, record_date: '2026-12-23' }), NOW).detail).toBe('JCP, quem tinha até 23/12')
  })
  it('título e soma', () => {
    expect(payoutsHeadline(null).title).toBe('Dividendos anunciados')
    expect(payoutsHeadline([payout({ you_receive: null })]).title).toBe('Nenhum dos seus papéis anunciou pagamento')
    expect(payoutsHeadline([payout()])).toEqual({ title: '1 dos seus papéis anunciou pagamento', lead: ['Você deve receber ', { money: 29.29 }, ' em janeiro, já sem o imposto.'] })
    const several = payoutsHeadline([payout(), payout({ symbol: 'AAPL34', payment_date: null, you_receive: 1, tax_status: 'unknown' })])
    expect(several.title).toBe('2 dos seus papéis anunciaram pagamento')
    expect(several.lead.at(-1)).toBe(', com parte ainda antes do imposto.')
  })
  it('do pagamento mais próximo ao sem data', () => {
    expect(byPayment([payout({ payment_date: null }), payout({ payment_date: '2027-02-01' }), payout()]).map(row => row.payment_date)).toEqual(['2027-01-29', '2027-02-01', null])
  })
})

it('cada assunto tem o próprio endereço', () => {
  expect(newsTabOf('dividendos')).toBe('dividendos')
  expect(newsTabOf('outra')).toBe('tudo')
  expect(newsTabs('regras').find(tab => tab.active)).toEqual({ label: 'Regras e impostos', to: { path: '/noticias', query: { assunto: 'regras' } }, active: true })
  expect(newsTabs('tudo')[0]!.to).toEqual({ path: '/noticias', query: {} })
})
