import { describe, expect, it } from 'vitest'
import type { Fund, Paper, Position } from '../../app/types/portfolio'
import { needsRate, paperRate, paperTax, rateText, termProgress } from '../../app/utils/fixed-income'
import { formatCnpj, fundTitle, needsAnswer } from '../../app/utils/funds'
import { dayChangePct, groupHoldings, holdingsOf, totalsOf, valueDates } from '../../app/utils/holdings'
import { concentration } from '../../app/utils/risk-text'

const position = (over: Partial<Position> = {}): Position => ({
  market: 'b3', symbol: 'AAAA3', name: 'Empresa A', asset_class: 'stock', quantity: 10, price: 20, price_date: '2026-12-29', invested: 150, value: 200, result: 50, result_pct: 33.3, day_change_pct: 1, ...over,
})
const paper = (over: Partial<Paper> = {}): Paper => ({
  id: 'p1', code: 'CDB1', name: 'CDB Banco Um', kind: 'cdb', issuer: 'Banco Um', is_matured: false, quantity: 1, invested: 1000, value: 1100, value_date: '2026-12-29',
  basis: 'estimated', gain: 100, gain_pct: 10, maturity_date: '2027-06-14', ...over,
})
const fund = (over: Partial<Fund> = {}): Fund => ({
  key: '11', name: 'FUNDO UM FIF', statement_name: 'FUNDO UM RF', cnpj: '11', tax_rule: 'long_term', units: 100.5, quota: 1.7483, value_date: '2026-12-28', value_basis: 'reported',
  invested: 150, gross: 175.7, result: 25.7, result_pct: 17.1, has_missing_history: false, movements: [], ...over,
})
const unrated = paper({ code: 'LIG1', name: 'LIG Banco Um', kind: 'lig', invested: 500, value: 500, basis: 'cost', cost_reason: 'rate_unknown', gain: null, gain_pct: null })

describe('tudo que a pessoa tem', () => {
  it('junta as três partes, da maior para a menor, com o peso sobre o total', () => {
    const rows = holdingsOf({ positions: [position()], papers: [paper()], funds: [fund()] })
    expect(rows.map(row => row.title)).toEqual(['CDB', 'AAAA3', 'Fundo Um RF'])
    expect(rows.reduce((sum, row) => sum + row.weight!, 0)).toBeCloseTo(100)
    expect(rows[0]!.detail).toBe('Banco Um, vence 14/06/2027')
    expect(rows[1]!.detail).toEqual(['Empresa A, ', { units: 10 }, ' × 20,00'])
    expect(rows[2]!.detail).toEqual([{ units: 100.5 }, ' cotas × 1,7483 em 28/12'])
  })
  it('sem preço fica fora do total e no fim; sem taxa conta pelo aplicado, com resultado zero', () => {
    const rows = holdingsOf({ positions: [position(), position({ symbol: 'BBBB3', price: null, value: null, result: null })], papers: [unrated] })
    expect(rows.at(-1)).toMatchObject({ key: 'BBBB3', state: 'no_price', weight: null })
    expect(rows[0]).toMatchObject({ key: 'LIG1', state: 'no_rate', result: null })
    expect(totalsOf(rows)).toMatchObject({ value: 700, invested: 650, result: 50 })
    expect(groupHoldings(rows).map(group => [group.assetClass, group.value, group.result])).toEqual([['fixed_income', 500, null], ['stock', 200, 50]])
  })
  it('custo desconhecido entra no total e não no resultado', () => {
    const totals = totalsOf(holdingsOf({ positions: [position({ invested: null, result: null })], funds: [fund()] }))
    expect(totals).toMatchObject({ value: 375.7, invested: 150, result: 25.7 })
  })
  it('classe só com papel sem preço não vira R$ 0,00', () => {
    expect(groupHoldings(holdingsOf({ positions: [position({ price: null, value: null })] }))[0]).toMatchObject({ value: null, weight: null })
  })
  it('a variação do dia é sobre tudo, não só sobre a bolsa', () => {
    expect(dayChangePct({ day_change: 10 }, 1010)).toBeCloseTo(1)
    expect(dayChangePct({ day_change: null }, 1010)).toBeNull()
    expect(dayChangePct(null, 1010)).toBeNull()
  })
  it('diz de quando é cada parte', () => {
    const now = new Date('2026-12-30T15:00:00Z')
    const rows = holdingsOf({ positions: [position()], papers: [paper()], funds: [fund()] })
    expect(valueDates(rows, '2026-12-29', now)).toEqual({
      long: 'Bolsa no fechamento de ontem, 29/12. Renda fixa e fundos: valores de 28 e 29/12.',
      short: 'Bolsa no fechamento de 29/12. Resto: 28 e 29/12.',
    })
    const old = holdingsOf({ papers: [paper(), paper({ code: 'B', value_date: '2026-06-10' }), paper({ code: 'C', value_date: '2026-11-03' })] })
    expect(valueDates(old, null, now).long).toBe('Renda fixa: valores de 10/06 a 29/12.')
    expect(valueDates(holdingsOf({ funds: [fund()] }), null, now).short).toBe('Fundos: 28/12.')
    const atCost = paper({ basis: 'cost', cost_reason: 'rate_unknown', value_date: '2026-09-10' })
    expect(valueDates(holdingsOf({ papers: [atCost] }), null, now).long).toBe('Renda fixa pelo valor aplicado.')
    expect(valueDates(holdingsOf({ papers: [atCost, paper({ code: 'B' })] }), null, now).long).toBe('Renda fixa: valor de 29/12.')
  })
  it('preço e cotas sem casas que só confundem', () => {
    const [row] = holdingsOf({ positions: [position({ price: 37.250001907348633 })] })
    expect(row!.detail.at(-1)).toBe(' × 37,25')
    const [held] = holdingsOf({ funds: [{ ...fund(), units: 310.1287365 }] })
    expect(held!.detail[0]).toEqual({ units: 310.129 })
  })
  it('taxa calculada é aproximada; a informada fica como a pessoa escreveu', () => {
    expect(paperRate(paper({ inferred_rate: 103.18 }))?.rate).toBe(103)
    expect(paperRate(paper({ inferred_rate: 92.46 }))?.rate).toBe(92.5)
    expect(paperRate(paper({ indexer: 'prefixed', inferred_rate: 13.04 }))?.rate).toBe(13)
    expect(paperRate(paper({ indexer: 'cdi', rate: 103.18, inferred_rate: 104 }))?.rate).toBe(103.18)
  })
  it('a maior posição sai de tudo; com um papel só, não compara', () => {
    expect(concentration(holdingsOf({ positions: [position()], papers: [paper()], funds: [fund()] })).title).toMatch(/^Sua maior posição é CDB Banco Um, com 74,5% da carteira\.$/)
    expect(concentration(holdingsOf({ papers: [paper()] }))).toEqual({ title: 'Tudo que você tem está em CDB Banco Um.', reference: '' })
    expect(concentration([]).title).toBe('')
  })
})

describe('renda fixa', () => {
  it('escreve a taxa como o banco escreve', () => {
    expect(rateText('cdi', 110)).toBe('110% do CDI')
    expect(rateText('cdi', 99.5)).toBe('99,5% do CDI')
    expect(rateText('ipca', 6.25)).toBe('IPCA + 6,25%')
    expect(rateText('selic', 0)).toBe('Selic')
    expect(rateText('prefixed', 12.5)).toBe('12,5% ao ano')
  })
  it('a informada vale mais que a calculada; a calculada diz que é', () => {
    expect(paperRate(paper({ indexer: 'cdi', rate: 105, inferred_rate: 110 }))).toEqual({ indexer: 'cdi', rate: 105, calculated: false })
    expect(paperRate(paper({ inferred_rate: 110 }))).toEqual({ indexer: 'cdi', rate: 110, calculated: true })
    expect(paperRate(paper({ indexer: 'prefixed', inferred_rate: 13 }))).toMatchObject({ indexer: 'prefixed' })
    expect(paperRate(paper())).toBeNull()
  })
  it('IPCA sem índice não é falta de taxa', () => {
    expect(needsRate(unrated)).toBe(true)
    expect(needsRate(paper({ basis: 'cost', cost_reason: 'index_not_available' }))).toBe(false)
  })
  it('imposto: isento só em papel isento; sem conta, nulo', () => {
    const tax = { iof: 0, income_tax: 0, net_value: 1100 }
    expect(paperTax(paper({ kind: 'lci', tax }))).toMatchObject({ exempt: true })
    expect(paperTax(paper({ tax }))).toMatchObject({ exempt: false, amount: 0 })
    expect(paperTax(paper({ tax: { iof: 2, income_tax: 20, net_value: 1078 } }))).toMatchObject({ amount: 22, label: 'IR e IOF estimados' })
    expect(paperTax(paper())).toBeNull()
  })
  it('o prazo vai de 0 a 100', () => {
    expect(termProgress('2026-01-01', '2026-01-11', '2026-01-06')).toBe(50)
    expect(termProgress('2026-01-01', '2026-01-11', '2027-01-01')).toBe(100)
  })
})

describe('fundos', () => {
  it('nome em maiúsculas fica legível, com as siglas; CNPJ com pontuação', () => {
    expect(fundTitle('LITORAL CREDITO DE RENDA FIF RF')).toBe('Litoral Credito de Renda FIF RF')
    expect(fundTitle('Litoral Crédito')).toBe('Litoral Crédito')
    expect(formatCnpj('00000000000101')).toBe('00.000.000/0001-01')
    expect(formatCnpj('12')).toBe('12')
  })
  it('só pergunta quando há opções', () => {
    expect(needsAnswer(fund({ cnpj: null, candidates: [{ cnpj: '1', name: 'A' }] }))).toBe(true)
    expect(needsAnswer(fund({ cnpj: null, candidates: [] }))).toBe(false)
    expect(needsAnswer(fund())).toBe(false)
  })
})
