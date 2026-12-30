import { describe, expect, it } from 'vitest'
import type { Summary, Upcoming, WealthYear } from '../../app/types/portfolio'
import {
  cdiSentence, dayReason, daysText, isEmptyWealth, joinNames, mayBeLate, monthPercent, monthsNote, movers, noPriceNotice, onlyExchange, roundPercent, soldSentence, startNote, unavailableNotice, upcomingRow, valueDates,
  withLivePrices, withoutCloseText, yearDecimals, yearTerms,
} from '../../app/utils/home'
import { emptyWealth, smallWealth, wealth } from '../e2e/home-data'

const now = new Date('2026-12-30T17:00:00Z')
const plain = (text: string) => text.replaceAll('\u00a0', ' ')
const day = (...changes: [string, number][]) => ({
  change: changes.reduce((sum, [, change]) => sum + change, 0), without_close: [] as string[],
  items: changes.map(([symbol, change]) => ({ symbol, name: symbol, asset_class: 'stock' as const, change, change_pct: 1 })),
})

it('nomes em lista e porcentagem sem "menos zero"', () => {
  expect([[], ['A'], ['A', 'B'], ['A', 'B', 'C'], ['A', 'B', 'C', 'D']].map(names => joinNames(names))).toEqual(['', 'A', 'A e B', 'A, B e C', 'A, B e mais 2'])
  expect([-0.04, 0.04, 2.06, -0.3].map(value => roundPercent(value))).toEqual(['0,0%', '0,0%', '+2,1%', '−0,3%'])
})

describe('por que mudou', () => {
  it('até três papéis, os que mais pesaram', () => {
    expect(dayReason(wealth.day!)).toBe('ITUB4 puxou para cima; PETR4 e WEGE3 seguraram.')
    expect(dayReason(day(['A', -50], ['B', -40], ['C', 10]))).toBe('A e B puxaram para baixo; C segurou.')
    expect(dayReason(day(['A', 5], ['B', 4]))).toBe('A e B puxaram para cima.')
  })
  it('quem puxou aparece mesmo quando os maiores movimentos são do lado contrário', () => {
    expect(dayReason(day(['A', -30], ['B', -29], ['C', -28], ['D', 27], ['E', 26], ['F', 40]))).toBe('F puxou para cima; A e B seguraram.')
    expect(dayReason(day(['A', -30], ['B', -29], ['C', -28], ['D', 25], ['E', 24], ['F', 23], ['G', 22]))).toBe('D puxou para cima; A e B seguraram.')
  })
  it('um papel só, nenhum movimento e fechamento que faltou', () => {
    expect(dayReason(day(['BOVA11', 6.83]))).toBe('Só BOVA11 tem preço de bolsa.')
    expect(dayReason({ ...day(['BOVA11', 6.83]), without_close: ['XPTO3'] })).toBe('BOVA11 puxou para cima.')
    expect(dayReason(day(['A', 0], ['B', 0]))).toBe('')
    expect(withoutCloseText(['XPTO3'])).toBe('Sem fechamento de XPTO3 nesse pregão, fora desta variação.')
  })
  it('a lista vai da maior alta à maior queda, só com os que mais pesaram', () => {
    expect(movers(wealth.day, 5).map(item => item.symbol)).toEqual(['ITUB4', 'IVVB11', 'AAPL34', 'WEGE3', 'PETR4'])
    expect(movers(smallWealth.day, 5)).toEqual([])
    expect(movers(null, 5)).toEqual([])
  })
})

describe('preço do momento', () => {
  const closing = { total: 1000, session_date: '2026-12-29', positions: [] } as unknown as Summary
  const live = { ...closing, total: 1010, session_date: '2026-12-30', day_change: 10, positions: [{ symbol: 'ITUB4', name: 'Itaú', asset_class: 'stock', day_contribution: 10, day_change_pct: 1 }] } as unknown as Summary
  it('soma só a diferença da bolsa, e a porcentagem é sobre tudo', () => {
    const { total, day } = withLivePrices(wealth, closing, live)
    expect(total).toBe(86380.14)
    expect(day).toMatchObject({ session_date: '2026-12-30', change: 10, items: [{ symbol: 'ITUB4', change: 10 }] })
    expect(day!.change_pct).toBeCloseTo(10 / 86370.14 * 100)
  })
  it('sem preço novo, fica como a API mandou', () => {
    expect(withLivePrices(wealth, closing, closing)).toBe(wealth)
    expect(withLivePrices(wealth, null, null)).toBe(wealth)
  })
})

describe('data dos valores', () => {
  it('junta os dias', () => {
    expect([['2026-12-29'], ['2026-12-28', '2026-12-29'], ['2026-11-30', '2026-12-02'], ['2026-12-26', '2026-12-28', '2026-12-29'], []].map(days => daysText(days, now)))
      .toEqual(['29/12', '28 e 29/12', '30/11 e 02/12', '26 a 29/12', ''])
  })
  it('diz de quando é cada parte, no computador e no celular', () => {
    expect(valueDates(wealth, { now })).toBe('Bolsa no fechamento de ontem, 29/12. Renda fixa e fundos: valores de 28 e 29/12.')
    expect(valueDates(wealth, { now, short: true })).toBe('Bolsa no fechamento de 29/12. Resto: 28 e 29/12.')
    expect(valueDates(wealth, { now, exchange: 'Preços de hoje, até 14:05.' })).toMatch(/^Preços de hoje, até 14:05\. Renda fixa/)
  })
  it('só fundos; papel sem taxa não puxa a data para a da aplicação', () => {
    const [fund] = wealth.classes.filter(row => row.asset_class === 'fund')
    expect(valueDates({ classes: [fund!], incomplete: [] }, { now, short: true })).toBe('Fundos: valores de 28 e 29/12.')
    const old = { ...wealth.classes[0]!, oldest_value_date: '2026-06-10' }
    expect(valueDates({ classes: [old], incomplete: smallWealth.incomplete }, { now })).toBe('Renda fixa: valores de 29/12.')
    expect(valueDates({ classes: [old], incomplete: [] }, { now })).toBe('Renda fixa: valores de 10/06 e 29/12.')
  })
  it('só desconfia de atraso com um dia útil inteiro no meio', () => {
    expect(mayBeLate('2026-12-29', now)).toBe(false)
    expect(mayBeLate('2026-12-28', now)).toBe(true)
    // De sexta para segunda não falta nada.
    expect(mayBeLate('2027-01-08', new Date('2027-01-11T12:00:00Z'))).toBe(false)
    expect(mayBeLate(null, now)).toBe(false)
  })
})

describe('fora do total', () => {
  const bova = { key: 'BOVA11', name: 'iShares', asset_class: 'etf' as const, reason: 'no_price' as const, invested: 2635.6 }
  it('sem preço: quais e quanto, separado para poder ser oculto', () => {
    expect(noPriceNotice([bova])).toEqual(['BOVA11 ainda não tem preço. Os ', { money: 2635.6 }, ' que você aplicou estão fora do total. O preço chega na manhã depois do próximo pregão.'])
    expect(noPriceNotice([bova, { ...bova, key: 'XPTO3', invested: null }])![0]).toMatch(/^BOVA11 e XPTO3 ainda não têm preço\. Eles estão fora/)
    expect(noPriceNotice(smallWealth.incomplete)).toBeNull()
  })
  it('classe que não foi lida; carteira vazia só quando nada falhou', () => {
    expect(unavailableNotice([])).toBeNull()
    expect(unavailableNotice(['fund'])).toBe('O total não conta fundos: essa parte não está disponível agora.')
    expect(unavailableNotice(['fund', 'fixed_income'])).toBe('O total não conta renda fixa nem fundos: essas partes não estão disponíveis agora.')
    expect(isEmptyWealth(emptyWealth)).toBe(true)
    expect(isEmptyWealth({ ...emptyWealth, unavailable_classes: ['fund'] })).toBe(false)
    expect(isEmptyWealth({ ...emptyWealth, started_on: '2026-01-02' })).toBe(false)
  })
})

describe('meses', () => {
  it('porcentagem sobre o dinheiro que estava lá, contando o que entrou', () => {
    expect(monthPercent({ earned: 1750, previous_value: 83285, contributions: 1500 })).toBeCloseTo(2.064, 2)
    expect(monthPercent({ earned: 2, previous_value: 0, contributions: 678 })).toBeCloseTo(0.295, 2)
    expect(monthPercent({ earned: 10, previous_value: 1000, contributions: -900 })).toBe(1)
    expect(monthPercent({ earned: 1, previous_value: 0, contributions: 0 })).toBeNull()
  })
  it('nota e começo da carteira', () => {
    expect(monthsNote(wealth, { hidden: false, shown: 12, now })).toBe('Com os proventos recebidos. Embaixo de cada mês, o valor da carteira em mil reais. Dezembro vai até hoje.')
    expect(monthsNote(wealth, { hidden: true, shown: 6, now })).toContain('Em porcentagem, porque os valores estão ocultos.')
    // A cópia é de ontem: "até hoje" seria mentira.
    expect(monthsNote(wealth, { hidden: false, shown: 6, now: new Date('2026-12-31T12:00:00Z') })).toContain('Dezembro vai até 30/12.')
    expect(monthsNote({ ...wealth, history_left_out: ['XPTO3'] }, { hidden: false, shown: 6, now })).toContain('Sem o histórico de XPTO3.')
    expect(startNote(smallWealth, now)).toBe('Sua carteira começou em março.')
    expect(startNote(wealth, now)).toBe('')
    // Com um mês vazio só, a frase não cabe ao lado das barras e vai para a nota.
    const late = { ...wealth, started_on: '2026-02-19', months: [{ exists: false as const, month: '2026-01', until: '2026-01-31' }, ...wealth.months.slice(1)] }
    expect(monthsNote(late, { hidden: false, shown: late.months.length, now })).toMatch(/^Sua carteira começou em fevereiro\. Com os/)
  })
})

describe('o ano em uma conta', () => {
  const year = wealth.year!
  const signed = (one: WealthYear) => yearTerms(one).reduce((sum, term) => sum + (term.operator === '+' ? term.value : -term.value), 0)
  it('fecha com o valor de hoje, em qualquer sinal', () => {
    for (const one of [year, smallWealth.year!, { ...year, contributions: -5000, earned: -300, income: 0, value: 54400 }]) expect(signed(one)).toBeCloseTo(one.value)
  })
  it('o que é zero some; o que saiu muda de nome', () => {
    expect(yearTerms(year).map(term => term.label)).toEqual(['em 31/12/2025', 'que você colocou', 'que o dinheiro rendeu', 'de proventos, já na sua conta'])
    expect(yearTerms(smallWealth.year!).map(term => term.key)).toEqual(['contributions', 'earned'])
    expect(yearTerms({ ...year, contributions: -5000, earned: -300 }).slice(1, 3)).toMatchObject([{ operator: '−', value: 5000, label: 'que você tirou' }, { operator: '−', value: 300, label: 'que o dinheiro perdeu' }])
    expect(yearTerms({ ...year, has_informed_positions: true })[1]!.label).toBe('que entrou na carteira')
    expect([yearDecimals(year), yearDecimals({ value: 812.4 })]).toEqual([0, 2])
  })
  it('CDI em reais, para mais, para menos e igual', () => {
    const text = (difference: number) => plain(cdiSentence({ ...year, cdi: { earned: 11048, difference, until: '2026-12-29' } }))
    expect(text(-843.86)).toBe('Os mesmos depósitos, a 100% do CDI, teriam rendido cerca de R$ 11.048: R$ 844 a mais, antes do imposto.')
    expect(text(140.97)).toContain('R$ 141 a menos')
    expect(text(0.3)).toContain('quase o mesmo')
    expect(cdiSentence({ cdi: null, income_has_gross: false })).toBe('')
    expect(cdiSentence({ cdi: null, income_has_gross: true })).toBe('Parte dos proventos está antes do imposto.')
  })
})

it('vai cair na conta: o que é estimado, o imposto e o que só vale hoje', () => {
  const [kncr, , lci, itub] = wealth.upcoming as [Upcoming, Upcoming, Upcoming, Upcoming]
  expect(upcomingRow(kncr)).toMatchObject({ title: 'KNCR11', note: 'rendimento', decimals: 2 })
  expect(upcomingRow(lci)).toMatchObject({ title: 'LCI Banco Litoral', note: 'vencimento, estimado', decimals: 0 })
  expect(upcomingRow(itub).note).toBe('JCP, sem o imposto')
  const now = new Date('2026-12-30T12:00:00Z')
  expect(upcomingRow({ ...kncr, date: '2027-06-30' }, now).note).toBe('rendimento')
  expect(upcomingRow({ ...kncr, date: '2027-12-30' }, now).note).toBe('rendimento, em 2027')
  expect(upcomingRow({ ...kncr, kind: 'other', tax: 'unknown' }).note).toBe('provento, antes do imposto')
  expect(upcomingRow({ ...lci, basis: 'current_value', tax: 'unknown' })).toMatchObject({ note: 'vencimento', isWorthToday: true })
})

it('diz quando o ano conta mais do que está na Carteira', () => {
  const year = { ...wealth.year!, previous_value: 0, earned: 420, income: 35 }
  expect(soldSentence({ year, result: 300 })).toBe('Conta também o que você já vendeu ou resgatou.')
  expect(soldSentence({ year, result: 385 })).toBe('')
  expect(soldSentence({ year: { ...year, previous_value: 500 }, result: 300 })).toBe('')
})

it('avisa que o total é só da bolsa', () => {
  const stocks = wealth.classes.filter(row => row.asset_class === 'stock')
  expect(onlyExchange({ classes: stocks, incomplete: [], unavailable_classes: [] })).toBe(true)
  expect(onlyExchange({ classes: stocks, incomplete: [], unavailable_classes: ['fund'] })).toBe(false)
  expect(onlyExchange(wealth)).toBe(false)
})
