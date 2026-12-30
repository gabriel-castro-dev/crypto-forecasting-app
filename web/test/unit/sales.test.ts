import { describe, expect, it } from 'vitest'
import type { SaleLeftOut, SalesMonth, SalesTax } from '../../app/types/portfolio'
import { countText, leftOutNote, leftOutReason, limitBar, limitRule, monthsAround, monthTitle, otherMonths, parseMonth, pickMonth, reminderTitle, resultRows, salesHeadline } from '../../app/utils/sales'

const NOW = new Date('2026-12-30T12:00:00Z')
type Group = SalesMonth['groups'][number]

const group = (name: Group['group'], over: Partial<Group> = {}): Group => ({
  group: name, sales: 0, sales_count: 0, calculated_count: 0, result: null, losses_used: 0, gain_after_losses: 0, loss_balance: 0, ...over,
})
const month = (over: Partial<SalesMonth> = {}, common: Partial<Group> = {}, fii: Partial<Group> = {}): SalesMonth => ({
  month: '2026-11', is_closed: true, stock_sales: 0, stock_sales_count: 0, stock_calculated_count: 0, stock_result: null, is_within_limit: true,
  gain_within_limit: 0, payment_deadline: null, not_calculated: [], warnings: [], is_complete: true, ...over, groups: [group('common', common), group('fii', fii)],
})
const sale = (reason: SaleLeftOut['reason']): SaleLeftOut => ({ symbol: 'XPTO3', trade_date: '2026-11-12', amount: 100, reason })
const text = (value: SalesMonth) => salesHeadline(value, NOW).map(part => (typeof part === 'string' ? part : 'money' in part ? `[${part.money}]` : '')).join('')

describe('resultado do mês', () => {
  it('ganho dentro do limite tem linha própria, com o resultado das ações', () => {
    const only = month({ stock_sales: 4210, stock_sales_count: 3, stock_calculated_count: 3, stock_result: 312.4, gain_within_limit: 312.4 }, { sales: 4210, sales_count: 3, calculated_count: 3 })
    expect(resultRows(only)).toMatchObject([{ label: 'Ações', count: 3, result: 312.4 }])

    const withEtf = month({ stock_sales: 4210, stock_sales_count: 3, stock_calculated_count: 3, stock_result: 312.4, gain_within_limit: 312.4 }, { sales: 5210, sales_count: 4, calculated_count: 4, result: 90, losses_used: 90 })
    expect(resultRows(withEtf)).toMatchObject([
      { label: 'Ações', result: 312.4, lossesUsed: 0 },
      { label: 'ETFs e BDRs', sales: 1000, count: 1, result: 90, lossesUsed: 90 },
    ])
  })
  it('fora da isenção, o grupo é uma conta só; grupo sem venda não aparece', () => {
    const above = month({ stock_sales: 24300, stock_sales_count: 5, stock_calculated_count: 3, stock_result: 2000, is_within_limit: false }, { sales: 25000, sales_count: 6, calculated_count: 4, result: 2140 })
    expect(resultRows(above)).toMatchObject([{ key: 'common', label: 'Ações, ETFs e BDRs', result: 2140 }])
    expect(countText(resultRows(above)[0]!)).toBe('6 vendas, 4 na conta')
    expect(resultRows(month({}, {}, { sales: 3166, sales_count: 1, calculated_count: 1, result: -92 }))).toMatchObject([{ label: 'FIIs', result: -92 }])
    expect(resultRows(month())).toEqual([])
  })
  it('resultado nulo ou ausente é "não calculado", nunca zero', () => {
    const row = resultRows(month({ stock_sales: 100, stock_sales_count: 1, is_complete: false }, { sales: 100, sales_count: 1, result: undefined }))[0]!
    expect(row).toMatchObject({ label: 'Ações', result: null })
    expect(countText(row)).toBe('1 venda, nenhuma na conta')
  })
})

describe('frase do mês', () => {
  it('ações primeiro; mês aberto diz "até agora"', () => {
    expect(text(month({ stock_sales: 24300, stock_sales_count: 1 }))).toBe('Você vendeu [24300] em ações em novembro')
    expect(text(month({ month: '2026-12', is_closed: false, stock_sales: 4210, stock_sales_count: 1 }))).toBe('Você vendeu [4210] em ações até agora, em dezembro')
  })
  it('sem ações, diz o que foi vendido; sem venda, diz isso', () => {
    expect(text(month({ month: '2025-07' }, { sales: 10, sales_count: 1 }, { sales: 20, sales_count: 1 }))).toBe('Você vendeu [10] em ETFs e BDRs e [20] em FIIs em julho de 2025')
    expect(text(month())).toBe('Nenhuma venda em novembro')
    expect(text(month({ not_calculated: [sale('unknown_asset')] }))).toBe('Não reconhecemos o que você vendeu em novembro')
  })
})

describe('limite', () => {
  it('barra: exatamente no limite ainda é dentro; acima, a escala cresce', () => {
    expect(limitBar(20000, 20000)).toEqual({ sold: 100, limit: null })
    const above = limitBar(24300, 20000)
    expect(above.sold).toBeCloseTo(96.15, 1)
    expect(above.limit).toBeCloseTo(79.14, 1)
  })
  it('a regra usa o limite do servidor', () => {
    expect(limitRule(20000).replaceAll('\u00a0', ' ')).toContain('até R$ 20 mil vendidos em ações')
    expect(limitRule(35500).replaceAll('\u00a0', ' ')).toContain('até R$ 35.500,00 vendidos')
  })
})

describe('fora da conta', () => {
  it('cada motivo tem texto, e só o que a pessoa resolve tem link', () => {
    expect(leftOutReason(sale('unknown_cost')).action?.to).toBe('/carteira/lancar?market=b3&symbol=XPTO3')
    expect(leftOutReason(sale('missing_history')).action?.to).toBe('/carteira/importar')
    expect(leftOutReason(sale('unknown_asset')).action?.to).toBe('/carteira/conferir')
    expect(leftOutReason(sale('unit'))).toEqual({ text: expect.stringContaining('unit') })
    expect(leftOutReason(sale('possible_day_trade')).action).toBeUndefined()
    expect(leftOutReason(sale('motivo_novo' as never)).text).toBeTruthy()
  })
  it('código desconhecido não é dito como parte do total vendido', () => {
    expect(leftOutNote([sale('unit'), sale('unknown_cost')])).toBe('Estão no total vendido, mas não no resultado.')
    expect(leftOutNote([sale('unknown_asset')])).toBe('')
    expect(leftOutNote([sale('unknown_asset'), sale('unit')])).toBe('A outra está no total vendido, mas não no resultado.')
  })
})

describe('lembrete', () => {
  const title = (groups: Group['group'][], above: boolean, key = '2026-11') => reminderTitle({ month: key, deadline: '2026-12-30', groups, has_gain_above_limit: above }, NOW)
  it('só fala em limite quando o ganho comum veio de ações acima dele', () => {
    expect(title(['common'], true)).toBe('Novembro teve ganho acima do limite')
    expect(title(['common', 'fii'], true)).toBe('Novembro teve ganho acima do limite e ganho com FIIs')
    expect(title(['common'], false)).toBe('Novembro teve ganho com ETFs e BDRs')
    expect(title(['common', 'fii'], false)).toBe('Novembro teve ganho com ETFs, BDRs e FIIs')
    expect(title(['fii'], true, '2025-12')).toBe('Dezembro de 2025 teve ganho com FIIs')
  })
})

describe('meses', () => {
  const data = (over: Partial<SalesTax> = {}): SalesTax => ({
    as_of: '2026-12-30', year: 2026, first_transaction_date: '2021-03-15', stock_sales_limit: 20000, years_with_sales: [2022, 2024, 2026], reminder: null, warnings: [], is_complete: true,
    months: ['2026-10', '2026-11', '2026-12'].map(key => month({ month: key }, key === '2026-10' ? { sales_count: 1 } : {})), ...over,
  })
  it('abre no pedido, depois no do lembrete, depois no atual', () => {
    expect(pickMonth(data(), '2026-10', '2026-11')?.month).toBe('2026-10')
    expect(pickMonth(data(), '2020-01', '2026-11')?.month).toBe('2026-11')
    expect(pickMonth(data(), null, null)?.month).toBe('2026-12')
    expect(pickMonth(data({ months: [] }), null, null)).toBeNull()
  })
  it('as setas pulam anos sem venda e param no mês atual', () => {
    expect(monthsAround(data(), '2026-10')).toEqual({ previous: '2024-12', next: '2026-11' })
    expect(monthsAround(data(), '2026-12')).toEqual({ previous: '2026-11', next: null })
    const past = data({ year: 2024, years_with_sales: [2024], months: [month({ month: '2024-12' })] })
    expect(monthsAround(past, '2024-12')).toEqual({ previous: null, next: '2026-01' })
  })
  it('lista só os outros meses com venda', () => {
    expect(otherMonths(data(), '2026-12').map(item => item.month)).toEqual(['2026-10'])
    expect(otherMonths(data(), '2026-10')).toEqual([])
  })
  it('mês da URL: formato e futuro', () => {
    expect(parseMonth('2026-12', NOW)).toBe('2026-12')
    for (const bad of ['2027-01', '2026-13', '1980-01', '2026-1', ['2026-01'], undefined]) expect(parseMonth(bad, NOW)).toBeNull()
    expect(monthTitle('2026-11')).toBe('Novembro de 2026')
  })
})
