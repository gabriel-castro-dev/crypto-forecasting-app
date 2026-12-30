import { describe, expect, it } from 'vitest'
import { decimalsOf, formatUnits, parseBrNumber, toInputNumber } from '../../app/utils/br-number'
import { compareBars, comparisonSentence, periodTitle } from '../../app/utils/comparison'
import { dropCopies, readCopy, writeCopy } from '../../app/utils/local-copy'
import { monthName, nextStep, type OrderToAnswer } from '../../app/utils/next-step'
import { classWeights, incomeAmounts, incomeYear, isEmptyPortfolio, sortPositions, splitUpcoming, taxNote } from '../../app/utils/portfolio'
import { approximate, drawdownText, riskHeadline, sectorRows, weightText } from '../../app/utils/risk-text'
import { splitEntry } from '../../app/utils/splits'
import { whatChanged } from '../../app/utils/what-changed'
import type { RuleChange } from '../../app/utils/rule-changes'
import type { NewsHighlights } from '../../app/types/news'
import type { Income, MissingSplit, PortfolioSignal, Position, Risk, Summary } from '../../app/types/portfolio'

const NOW = new Date('2026-12-30T12:00:00Z')

const position = (over: Partial<Position> = {}): Position => ({
  market: 'b3', symbol: 'ITUB4', name: 'Itaú', asset_class: 'stock', quantity: 100, value: 1000, weight_pct: 50, day_change_pct: 1, day_contribution: 10, has_missing_history: false, ...over,
})
const summary = (over: Partial<Summary> = {}): Summary => ({
  total: 2000, invested: 1800, session_date: '2026-12-29', last_transaction_date: '2026-12-10', unpriced_count: 0,
  positions: [position()], year: null, open_issues: { unrecognized: [], differences: [] }, ...over,
})
const income = (over: Partial<Income> = {}): Income => ({
  symbol: 'KNCR11', name: 'Kinea', kind: 'fii_income', status: 'paid', quantity: 50, gross_amount: 52.5, net_amount: 52.5, tax_status: 'exempt', record_date: '2026-12-15', payment_date: '2026-12-29', ...over,
})
const signal = (over: Partial<PortfolioSignal> = {}): PortfolioSignal => ({
  symbol: 'WEGE3', name: 'WEG', kind: 'risk_up', reason_values: {}, date: '2026-12-29', horizon_sessions: 5, is_fallback: false, is_new: true, ...over,
})

const split = (over: Partial<MissingSplit>): MissingSplit => ({ symbol: 'MGLU3', name: 'Magazine Luiza', kind: 'split', ex_date: '2026-12-10', ratio: 2, quantity_before: 100, quantity_after: 200, entry_quantity: 100, ...over })

describe('próximo passo', () => {
  const unrecognized = [{ source_symbol: 'ELET3', quantity: 40, first_date: '2021-03-10' }]
  const differences = [{ symbol: 'ITUB4', name: 'Itaú', computed_quantity: 180, reported_quantity: 200, reported_date: '2026-12-29' }]
  const order = (over: Partial<OrderToAnswer> = {}): OrderToAnswer => ({ id: '1', state: 'handed_off', needs_answer: true, side: 'buy', symbol: 'WEGE3', quantity: 50, limit_price: 46.5, confirmed_at: '2026-12-28T12:00:00Z', ...over })
  const all = summary({ open_issues: { unrecognized, differences }, last_transaction_date: '2026-01-10' })

  it('segue a ordem do design e mostra um só', () => {
    expect(nextStep({ summary: null, now: NOW })?.kind).toBe('start')
    expect(nextStep({ summary: all, orders: [order({ state: 'expired', id: '2' }), order()], now: NOW })).toMatchObject({ kind: 'order', order: { id: '1' } })
    expect(nextStep({ summary: all, orders: [order({ state: 'expired' })], now: NOW })?.kind).toBe('expired-order')
    expect(nextStep({ summary: all, orders: [order({ needs_answer: false })], now: NOW })?.kind).toBe('unrecognized')
    expect(nextStep({ summary: summary({ open_issues: { unrecognized: [], differences } }), now: NOW })?.kind).toBe('difference')
    expect(nextStep({ summary: summary(), now: NOW })).toBeNull()
  })
  it('pergunta se mudou só depois de 45 dias, e "Não mudou" esconde', () => {
    const at = (last: string) => nextStep({ summary: summary({ last_transaction_date: last }), now: NOW })
    expect(at('2026-11-15')).toBeNull()
    expect(at('2026-11-14')).toEqual({ kind: 'outdated', since: '2026-11-14' })
    expect(nextStep({ summary: summary({ last_transaction_date: '2026-01-01' }), unchangedUntil: '2027-01-10T00:00:00Z', now: NOW })).toBeNull()
    expect(nextStep({ summary: summary({ last_transaction_date: '2026-01-01' }), unchangedUntil: '', now: NOW })?.kind).toBe('outdated')
    expect(monthName('2026-11-14', NOW)).toBe('novembro')
    expect(monthName('2025-11-14', NOW)).toBe('novembro de 2025')
  })
  it('vendas com prazo aberto vêm depois das ordens e antes do resto; "Já resolvi" e prazo vencido escondem', () => {
    const due = (deadline: string) => summary({ open_issues: { unrecognized, differences, sales_deadline: { month: '2026-11', deadline } } })
    expect(nextStep({ summary: due('2026-12-30'), now: NOW })).toEqual({ kind: 'sales', month: '2026-11', deadline: '2026-12-30' })
    expect(nextStep({ summary: due('2026-12-30'), orders: [order()], now: NOW })?.kind).toBe('order')
    expect(nextStep({ summary: due('2026-12-30'), salesResolved: '2026-10', now: NOW })?.kind).toBe('sales')
    expect(nextStep({ summary: due('2026-12-30'), salesResolved: '2026-11', now: NOW })?.kind).toBe('unrecognized')
    expect(nextStep({ summary: due('2026-12-29'), now: NOW })?.kind).toBe('unrecognized')
  })
  it('desdobramento não lançado vem antes da quantidade que não bate; "Já está certo" esconde', () => {
    const missing_splits = [split({})]
    const at = summary({ open_issues: { unrecognized: [], differences, missing_splits } })
    expect(nextStep({ summary: at, now: NOW })).toEqual({ kind: 'split', items: missing_splits })
    expect(nextStep({ summary: at, splitsSettled: ['MGLU3@2026-12-10'], now: NOW })?.kind).toBe('difference')
    expect(nextStep({ summary: summary({ open_issues: { unrecognized, differences, missing_splits } }), now: NOW })?.kind).toBe('unrecognized')
  })
  it('o ajuste segue o que o servidor pediu; sem unidade inteira, zera o ativo', () => {
    expect(splitEntry(split({}))).toMatchObject({ symbol: 'MGLU3', kind: 'split', quantity: 100, trade_date: '2026-12-10' })
    expect(splitEntry(split({ kind: 'reverse_split', ratio: 0.1, quantity_before: 5, quantity_after: 0, entry_quantity: 0 }))).toMatchObject({ kind: 'adjustment', quantity: -5 })
  })
  it('carteira criada e vazia ainda é "sem carteira"', () => {
    expect(isEmptyPortfolio(summary({ positions: [], last_transaction_date: null }))).toBe(true)
    // Vendeu tudo: tem história, não é convite.
    expect(isEmptyPortfolio(summary({ positions: [] }))).toBe(false)
  })
})

describe('o que mudou', () => {
  it('provento pago, o que mais pesou e sinal novo, sem repetir ativo', () => {
    const items = whatChanged({
      summary: summary({ positions: [position(), position({ symbol: 'PETR4', day_change_pct: -2.14, day_contribution: -101.88 })] }),
      received: [income(), income({ symbol: 'HGLG11', payment_date: '2026-12-28' })],
      signals: [signal({ symbol: 'PETR4' }), signal({ is_new: false, symbol: 'VALE3' }), signal({ kind: 'stronger_than_ibovespa', symbol: 'BBAS3' }), signal()],
      now: NOW,
    })
    expect(items.map(item => item.title)).toEqual(['PETR4 caiu 2,14%', 'KNCR11 pagou rendimento', 'O risco de WEGE3 subiu'])
    expect(items[1]?.detail).toEqual(['Você recebeu ', { money: 52.5 }, '', ' em 29/12.'])
    expect(items[0]?.detail).toContainEqual({ money: -101.88, sign: true })
  })
  it('movimento pequeno não entra; faixa diz os números', () => {
    const quiet = summary({ positions: [position({ day_contribution: 2 })] })
    expect(whatChanged({ summary: quiet, received: [], signals: [], now: NOW })).toEqual([])
    const [item] = whatChanged({ summary: quiet, received: [], signals: [signal({ kind: 'above_range', reason_values: { upper: 39.8, price: 40.15 } })], now: NOW })
    expect(String(item?.detail).replaceAll('\u00a0', ' ')).toBe('A faixa de 1 semana ia até R$ 39,80; fechou em R$ 40,15.')
  })
})

describe('notícias em "o que mudou"', () => {
  const petr = position({ symbol: 'PETR4', day_change_pct: -2.14, day_contribution: -101.88, weight_pct: 12 })
  const weg = position({ symbol: 'WEGE3', day_contribution: 1, weight_pct: 14 })
  const fact = (symbol: string, news_id: number, over = {}) => ({ symbol, news_id, published_at: '2026-12-29T22:05:00Z', time_known: true, ...over })
  const move = { symbol: 'PETR4', session_date: '2026-12-29', items_count: 2 }
  const changed = (news: NewsHighlights | null, over: Partial<Parameters<typeof whatChanged>[0]> = {}) =>
    whatChanged({ summary: summary({ positions: [petr, weg] }), received: [], signals: [], news, now: NOW, ...over })

  it('liga ao que saiu no dia só com variação forte, texto e o mesmo pregão', () => {
    expect(changed({ moves: [move], material_facts: [] })[0]).toMatchObject({ to: '/ativo/b3/PETR4#por-que-mexeu' })
    expect(changed({ moves: [move], material_facts: [] })[0]?.detail).toContain(' Veja o que saiu nesse dia.')
    for (const other of [null, { ...move, items_count: 0 }, { ...move, session_date: '2026-12-28' }, { ...move, symbol: 'WEGE3' }]) {
      const [item] = changed({ moves: other ? [other] : [], material_facts: [] })
      expect(item?.to).toBe('/ativo/b3/PETR4')
      expect(item?.detail).not.toContain(' Veja o que saiu nesse dia.')
    }
    expect(changed(null)).toHaveLength(1)
  })
  it('um fato relevante: o de maior peso fora da lista, com a hora só quando ela é conhecida', () => {
    const items = changed({ moves: [], material_facts: [fact('PETR4', 1), fact('BBAS3', 2), fact('WEGE3', 3)] })
    expect(items.map(item => item.title)).toEqual(['PETR4 caiu 2,14%', 'WEGE3 publicou um fato relevante'])
    expect(items[1]).toMatchObject({ detail: ['Documento oficial de 29/12, 19:05.'], to: '/ativo/b3/WEGE3#noticias' })
    const [, dayOnly] = changed({ moves: [], material_facts: [fact('WEGE3', 3, { published_at: '2026-12-29T03:00:00Z', time_known: false })] })
    expect(dayOnly?.detail).toEqual(['Documento oficial de 29/12.'])
  })
  it('junta o mesmo documento em dois ativos e não repete nenhum deles', () => {
    const quiet = summary({ positions: [position({ symbol: 'PETR3', weight_pct: 5, day_contribution: 0 }), { ...petr, day_contribution: 0 }] })
    const facts = { moves: [], material_facts: [fact('PETR3', 1), fact('PETR4', 1)] }
    expect(changed(facts, { summary: quiet, signals: [signal({ symbol: 'PETR3' })] }).map(item => item.title)).toEqual(['PETR4 e PETR3 publicaram um fato relevante'])
    // PETR4 já está na lista: o documento é o mesmo, então PETR3 também não entra.
    expect(changed(facts)).toHaveLength(1)
  })
  it('respeita o limite de 3 e fica à frente do sinal novo', () => {
    const items = changed({ moves: [move], material_facts: [fact('WEGE3', 3)] }, { received: [income()], signals: [signal({ symbol: 'VALE3' })] })
    expect(items.map(item => item.symbol)).toEqual(['PETR4', 'KNCR11', 'WEGE3'])
  })
  it('mudança de regra fica à frente do fato relevante e não tira a vez do ativo que cita', () => {
    const rule: RuleChange = {
      id: 'regra', title: 'Fundos passam a pagar 5%', topic: 'imposto', effective_date: '2027-01-01', published_on: '2026-12-30', checked_on: '2026-12-30',
      what_changes: '', who: '', when: '', what_to_do: '', affects: { asset_classes: ['fii'], crypto_mode: false }, sources: [],
    }
    const news = { moves: [], material_facts: [fact('WEGE3', 3)] }
    const ruleChange = { change: rule, symbols: ['KNCR11', 'HGLG11'] }
    const items = changed(news, { received: [income()], ruleChange })
    expect(items.map(item => item.symbol)).toEqual(['PETR4', 'KNCR11', 'regra'])
    expect(items[2]).toMatchObject({ title: rule.title, detail: ['Regra nova em 01/01/2027. Pode afetar KNCR11 e HGLG11.'], to: '/mudancas/regra' })
    expect(changed(null, { ruleChange, now: new Date('2027-01-02T12:00:00Z') }).at(-1)?.detail).toEqual(['Regra nova desde 01/01/2027. Pode afetar KNCR11 e HGLG11.'])
  })
})

describe('comparação', () => {
  it('escreve a conclusão', () => {
    expect(comparisonSentence({ portfolio: 11.8, cdi: 13.9, ibov: 3.2 })).toBe('rendeu mais que o Ibovespa e menos que o CDI')
    expect(comparisonSentence({ portfolio: 15, cdi: 13.9, ibov: 3.2 })).toBe('rendeu mais que o Ibovespa e o CDI')
    expect(comparisonSentence({ portfolio: 13.92, cdi: 13.9, ibov: null })).toBe('rendeu igual ao CDI')
    expect(comparisonSentence({ portfolio: -2.1, cdi: 1, ibov: -5 })).toBe('caiu 2,1%, resultado melhor que o do Ibovespa e pior que o do CDI')
  })
  it('título diz desde quando', () => {
    expect(periodTitle('ytd', '2026-01-01', NOW)).toBe('Em 2026')
    expect(periodTitle('ytd', '2026-12-02', NOW)).toBe('Desde 02/12')
    expect(periodTitle('6m', '2026-06-30', NOW)).toBe('Nos últimos 6 meses')
    expect(periodTitle('12m', '2026-06-30', NOW)).toBe('Desde 30/06')
    expect(periodTitle('all', '2021-03-10', NOW)).toBe('Desde 10/03/2021')
  })
  it('valor negativo sai para a esquerda do zero', () => {
    expect(compareBars([10, 5]).bars).toEqual([{ left: 0, width: 100 }, { left: 0, width: 50 }])
    expect(compareBars([-10, 10])).toEqual({ zero: 50, bars: [{ left: 0, width: 50 }, { left: 50, width: 50 }] })
    expect(compareBars([0, 0]).bars[0]).toEqual({ left: 0, width: 0 })
  })
})

describe('posições e proventos', () => {
  it('ordena, com quem não tem dado no fim nos dois sentidos', () => {
    const rows = [position({ symbol: 'A', value: null }), position({ symbol: 'B', value: 1 }), position({ symbol: 'C', value: 2 })]
    expect(sortPositions(rows, 'value', true).map(r => r.symbol)).toEqual(['C', 'B', 'A'])
    expect(sortPositions(rows, 'value', false).map(r => r.symbol)).toEqual(['B', 'C', 'A'])
    expect(classWeights([position({ asset_class: 'fii', weight_pct: 30 }), position({ weight_pct: 70 })]).map(c => [c.key, c.label, c.weight])).toEqual([['stock', 'Ações', 70], ['fii', 'FIIs', 30]])
  })
  it('líquido nulo é "antes do imposto"; sem data vai para depois', () => {
    expect(incomeAmounts({ gross_amount: 18.4, net_amount: null })).toEqual({ main: 18.4, beforeTax: null, unknownTax: true })
    expect(incomeAmounts({ gross_amount: 35.5, net_amount: 29.29 })).toEqual({ main: 29.29, beforeTax: 35.5, unknownTax: false })
    const rows = [income({ payment_date: '2027-01-14' }), income({ payment_date: null }), income({ payment_date: '2027-03-01' })]
    expect(splitUpcoming(rows, '2027-01-29').soon).toHaveLength(1)
    expect(splitUpcoming(rows, '2027-01-29').later).toHaveLength(2)
    expect(taxNote([income({ tax_status: 'unknown', net_amount: null })])).toContain('antes do imposto')
    expect(taxNote([income()])).toBe('')
  })
  it('em janeiro, sem nada no ano novo, mostra o último ano com pagamento', () => {
    const rows = [{ month: '2026-03', amount: 10 }, { month: '2026-12', amount: 5 }]
    expect(incomeYear(rows, 2027)).toMatchObject({ year: 2026, total: 15 })
    expect(incomeYear([], 2027)).toMatchObject({ year: 2027, total: 0 })
  })
})

describe('raio-x', () => {
  const risk = (over: Partial<Risk> = {}): Risk => ({ positions_count: 7, top_position: { symbol: 'ITUB4', weight_pct: 19.8 }, top3_weight_pct: 49, equal_weight_pct: 14.3, sector_weights: [], class_weights: [], ...over })
  it('usa fração só quando ela é boa', () => {
    expect(weightText(19.8)).toBe('1/5')
    expect(weightText(23.4)).toBe('23,4%')
    expect(riskHeadline(risk())).toEqual({
      title: 'Sua maior posição é ITUB4, com 1/5 da carteira. As 3 maiores somam 49%.',
      reference: 'Se os 7 ativos tivessem partes iguais, cada um teria 14,3%.',
    })
    expect(riskHeadline(risk({ positions_count: 3 })).title).not.toContain('As 3 maiores')
    expect(riskHeadline(risk({ positions_count: 1 })).title).toBe('Toda a sua carteira está em ITUB4.')
  })
  it('valores aproximados, queda e setores', () => {
    expect([approximate(768.4), approximate(12345), approximate(7), approximate(0)]).toEqual([770, 12000, 7, 0])
    const fall = { max_drawdown_pct: -12.4, start_date: '2026-10-14', end_date: '2026-10-26', to_recover_pct: 2.8 }
    expect(drawdownText(fall, NOW)).toBe('De 14 a 26/10. Ainda faltam 2,8% para voltar ao topo.')
    expect(drawdownText({ ...fall, start_date: '2026-09-30', to_recover_pct: 0 }, NOW)).toBe('De 30/09 a 26/10. Já voltou ao topo.')
    const many = Array.from({ length: 10 }, (_, i) => ({ sector: `S${i}`, weight_pct: 10 }))
    expect(sectorRows(risk({ sector_weights: many }))).toHaveLength(8)
    expect(sectorRows(risk({ sector_weights: many })).at(-1)).toEqual({ label: 'Outros', weight: 30 })
    expect(sectorRows(risk({ sector_weights: [{ sector: null, asset_class: 'fii', weight_pct: 100 }] }))[0]?.label).toBe('FIIs')
  })
})

describe('número digitado', () => {
  it.each([['1.584,00', 1584], ['158,4', 158.4], ['158.40', 158.4], ['1.000', 1000], ['0.125', 0.125], ['R$ 31,80', 31.8], [',5', 0.5], ['10', 10]])('%s', (text, value) => {
    expect(parseBrNumber(text)).toBe(value)
  })
  it.each(['', 'abc', '-5', '1,2,3', '1.2.3', '12.34,5'])('recusa "%s"', (text) => {
    expect(parseBrNumber(text)).toBeNull()
  })
  it('volta para o campo sem mudar o valor', () => {
    expect([formatUnits(1500), formatUnits(12.5), toInputNumber(1584, 2), decimalsOf(0.1234)]).toEqual(['1.500', '12,5', '1584,00', 4])
    expect(parseBrNumber(toInputNumber(1234.5))).toBe(1234.5)
  })
})

it('depois de gravar, só as cópias da carteira da pessoa somem', () => {
  const store = new Map<string, string>()
  const storage = new Proxy({
    getItem: (key: string) => store.get(key) ?? null, setItem: (key: string, value: string) => void store.set(key, value), removeItem: (key: string) => void store.delete(key),
  } as unknown as Storage, { ownKeys: () => [...store.keys()], getOwnPropertyDescriptor: () => ({ enumerable: true, configurable: true }) })
  const copy = { data: 1, dataDate: null, seenAt: new Date().toISOString() }
  writeCopy(storage, 'a', 'portfolio:summary', copy)
  writeCopy(storage, 'a', 'outra', copy)
  writeCopy(storage, 'b', 'portfolio:summary', copy)
  dropCopies(storage, 'a', 'portfolio:')
  expect([readCopy(storage, 'a', 'portfolio:summary'), readCopy(storage, 'a', 'outra'), readCopy(storage, 'b', 'portfolio:summary')].map(Boolean)).toEqual([false, true, true])
})
