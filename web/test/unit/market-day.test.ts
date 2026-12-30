import { describe, expect, it } from 'vitest'
import { dayLineNote, heaviestOfMine, marketDayView, portfolioEffect } from '../../app/utils/market-day'
import type { MarketSession, NewsItem, SessionNumbers } from '../../app/types/news'

const mover = (symbol: string, change_pct: number) => ({ symbol, name: symbol, asset_class: 'stock' as const, close: 10, change_pct })
const mine = (symbol: string, change: number, change_pct: number) => ({ symbol, name: symbol, asset_class: 'stock' as const, change, change_pct })
const portfolio = (change: number, change_pct: number, items: ReturnType<typeof mine>[], without_close: string[] = []) =>
  ({ session_date: '2026-12-29', previous_date: '2026-12-28', change, change_pct, items, without_close })

function numbers(pct: number | null, over: Partial<SessionNumbers> = {}): SessionNumbers {
  return { session_date: '2026-12-29', ibovespa: { points: 144310, change_pct: pct }, dollar: null, gainers: [mover('AAAA3', 5)], losers: [mover('BBBB3', -4)], portfolio: null, ...over }
}
function session(over: Partial<MarketSession> = {}): MarketSession {
  return {
    status: 'complete', closed_session: '2026-12-29', headlines: [], numbers: numbers(0.21),
    today: { date: '2026-12-30', has_session: true, closed_reason: null, next_opening: '2026-12-30T13:00:00Z' }, ...over,
  }
}
const headline = { id: 1, title: 'Bolsa fecha' } as NewsItem

describe('título e data do pregão', () => {
  it('pregão de ontem', () => {
    expect(marketDayView(session())).toMatchObject({
      title: 'A bolsa subiu 0,21% ontem', lead: null, date: 'Pregão de terça, 29/12.', more: 'O resumo de hoje sai depois do fechamento.', headlines: [],
    })
  })
  it('depois do fim de semana, do próprio dia, parada, antigo e sem a variação', () => {
    const at = (today: string, day: string, pct: number | null) => marketDayView(session({
      closed_session: day, numbers: numbers(pct, { session_date: day }), today: { date: today, has_session: true, next_opening: '2027-01-12T13:00:00Z' },
    }))!
    expect(at('2027-01-11', '2027-01-08', -0.84)).toMatchObject({ title: 'A bolsa caiu 0,84% na sexta', date: 'Pregão de sexta, 08/01.' })
    expect(at('2026-12-30', '2026-12-30', 0.21)).toMatchObject({ title: 'A bolsa subiu 0,21% hoje', date: 'Pregão de hoje, 30/12, já fechado.', more: '' })
    expect(at('2026-12-30', '2026-12-29', -0.04).title).toBe('A bolsa ficou parada ontem')
    expect(at('2026-12-30', '2026-12-22', 1).title).toBe('A bolsa subiu 1,00% em 22/12')
    expect(at('2026-12-30', '2026-12-29', null).title).toBe('Como foi a bolsa ontem')
  })
  it('dia sem pregão diz o motivo, quando volta e de quando são os números', () => {
    const today = { date: '2027-01-01', has_session: false, closed_reason: 'Feriado de Ano-Novo', next_opening: '2027-01-04T13:00:00Z' }
    const view = marketDayView(session({ closed_session: '2026-12-30', numbers: numbers(0.47, { session_date: '2026-12-30' }), today }))
    expect(view).toMatchObject({
      title: 'Hoje a bolsa não abre', lead: 'Feriado de Ano-Novo. A bolsa volta na segunda, 04/01, às 10h.',
      date: 'Os números abaixo são do último pregão, quarta, 30/12.', more: '', isClosedDay: true,
    })
    const sunday = { date: '2027-01-10', has_session: false, closed_reason: 'Fim de semana', next_opening: '2027-01-11T13:30:00Z' }
    expect(marketDayView(session({ today: sunday }))!.lead).toBe('Fim de semana. A bolsa volta amanhã, 11/01, às 10h30.')
  })
})

describe('noite em que só há manchetes', () => {
  const evening = { status: 'headlines_only' as const, closed_session: '2026-12-30', headlines: [headline] }
  it('mostra as manchetes do pregão que fechou e nunca os números do anterior', () => {
    const view = marketDayView(session(evening))!
    expect(view.title).toBe('A bolsa já fechou hoje')
    expect(view.lead).toMatch(/^Os números entram de manhã\./)
    expect(view.date).toBe('Pregão de quarta, 30/12.')
    expect(view.numbers).toBeNull()
    expect(view.headlines).toHaveLength(1)
  })
  it('de madrugada, o pregão já é o de ontem', () => {
    const view = marketDayView(session({ ...evening, closed_session: '2026-12-29' }))!
    expect(view.title).toBe('Como foi a bolsa ontem')
    expect(view.lead).toMatch(/^Os números ainda não chegaram\./)
  })
  it('sem manchete, ficam os números do anterior, com a data deles e o que falta', () => {
    const view = marketDayView(session({ ...evening, headlines: [] }))!
    expect(view).toMatchObject({ title: 'A bolsa subiu 0,21% ontem', date: 'Pregão de terça, 29/12.', more: 'Os números de quarta, 30/12, ainda não chegaram.' })
  })
  it('sem número e sem manchete, o bloco some; com número, as manchetes não entram', () => {
    expect(marketDayView(session({ ...evening, headlines: [], numbers: null }))).toBeNull()
    expect(marketDayView(session({ headlines: [headline] }))!.headlines).toEqual([])
  })
})

describe('efeito na carteira', () => {
  it('quem puxou e quem segurou', () => {
    const day = portfolio(106.48, 0.26, [mine('ITUB4', 144.75, 1.92), mine('IVVB11', 28, 0.48), mine('WEGE3', -33.05, -0.62), mine('PETR4', -53.76, -1.14)])
    expect(portfolioEffect(numbers(0.21, { portfolio: day }))).toEqual({
      text: 'A sua parte na bolsa subiu 0,26%', change: 106.48, pct: null, pulled: 'ITUB4 puxou para cima', held: 'PETR4 e WEGE3 seguraram',
    })
  })
  it('quem puxou aparece mesmo sendo o menor movimento', () => {
    const day = portfolio(-3, -0.1, [mine('AAAA3', 10, 1), mine('BBBB3', 9, 1), mine('CCCC3', 8, 1), mine('DDDD3', -30, -1)])
    expect(portfolioEffect(numbers(0.21, { portfolio: day }))).toMatchObject({ pulled: 'DDDD3 puxou para baixo', held: 'AAAA3 e BBBB3 seguraram' })
  })
  it('um papel só: junto, para o outro lado ou parado', () => {
    const only = (pct: number, change = pct * 30) => portfolio(change, pct, [mine('BOVA11', change, pct)])
    expect(portfolioEffect(numbers(0.21, { portfolio: only(0.21, 6.83) }))).toMatchObject({ text: 'O seu BOVA11 foi junto', change: 6.83, pct: '+0,21%' })
    expect(portfolioEffect(numbers(0.21, { portfolio: only(-1) }))!.text).toBe('O seu BOVA11 foi para o outro lado')
    expect(portfolioEffect(numbers(0.01, { portfolio: only(-1) }))).toMatchObject({ text: 'O seu BOVA11 caiu 1,00%', pct: null })
    expect(portfolioEffect(numbers(0.21, { portfolio: only(0) }))).toMatchObject({ text: 'O seu BOVA11 ficou parado', change: null })
  })
  it('sem carteira não há frase', () => {
    expect(portfolioEffect(numbers(0.21))).toBeNull()
    expect(portfolioEffect(numbers(0.21, { portfolio: portfolio(0, 0, []) }))).toBeNull()
  })
})

it('até 6 papéis da pessoa, os que mais pesaram em reais', () => {
  const day = portfolio(1, 1, [1, -8, 3, 4, 5, 6, 7].map((change, i) => mine(`P${i}`, change, change)))
  expect(heaviestOfMine(day).map(item => item.change)).toEqual([-8, 7, 6, 5, 4, 3])
  expect(heaviestOfMine(null)).toEqual([])
})

it('nota embaixo da linha', () => {
  expect(dayLineNote(numbers(0.21))).toBe('Entre as ações mais negociadas, AAAA3 teve a maior alta e BBBB3, a maior queda.')
  expect(dayLineNote(numbers(0.21, { losers: [], portfolio: portfolio(1, 1, [mine('BOVA11', 1, 1)]) })))
    .toBe('Entre as ações mais negociadas, AAAA3 teve a maior alta. Renda fixa e fundos não têm preço de pregão.')
})
