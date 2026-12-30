import { describe, expect, it } from 'vitest'
import { checkFiles, importAction, importForm, leftOutReasons, newEntries, toResolutions } from '../../app/utils/import-files'
import { dateLabels, monthColumns, niceTicks, performanceChart, spreadLabels, tableRows } from '../../app/utils/line-chart'
import { emptyEntry, entryFrom, entrySchema, entryTotal, toTransaction, type EntryState } from '../../app/utils/transaction-form'
import type { ImportPreview, Transaction } from '../../app/types/portfolio'

describe('arquivos da B3', () => {
  const file = (name: string, size = 10) => ({ name, size })
  it('separa o que não serve antes de enviar', () => {
    const { accepted, refused, problem } = checkFiles([file('mov.XLSX'), file('fundos.PDF'), file('foto.png'), file('grande.xlsx', 6 * 1024 * 1024), file('grande.pdf', 3 * 1024 * 1024)])
    expect(accepted.map(f => f.name)).toEqual(['mov.XLSX', 'fundos.PDF'])
    expect(refused.map(f => f.reason)).toEqual([expect.stringContaining('não é Excel'), expect.stringContaining('passa de 5 MB'), expect.stringContaining('passa de 2 MB')])
    expect(problem).toBeNull()
    expect(checkFiles(Array.from({ length: 11 }, () => file('a.xlsx'))).problem).toContain('até 10')
    expect(checkFiles(Array.from({ length: 4 }, () => file('a.xlsx', 4.5 * 1024 * 1024))).problem).toContain('15 MB')
  })
  it('manda os arquivos e as respostas nos campos que a API espera', () => {
    const resolutions = toResolutions({ ELET3: 'AXIA3' }, ['ELET3', 'XPTO3'])
    expect(resolutions).toEqual([{ source_symbol: 'ELET3', symbol: 'AXIA3', later: false }, { source_symbol: 'XPTO3', later: true }])
    const form = importForm([new File(['x'], 'a.xlsx'), new File(['y'], 'b.xlsx')], resolutions)
    expect(form.getAll('files')).toHaveLength(2)
    expect(JSON.parse(String(form.get('resolutions')))).toEqual(resolutions)
    expect(importForm([], []).has('resolutions')).toBe(false)
  })
  it('sem lançamento novo, a Posição ainda serve para conferir', () => {
    const preview = (over: Partial<ImportPreview>): ImportPreview => ({ files: [{ file_name: 'a', ignored: 0, rejected: [], report_type: 'movements' }], new: 0, existing: 3, unrecognized: 0, lines: [], unrecognized_symbols: [], ...over })
    expect(importAction(preview({ new: 2, unrecognized: 1 }))).toBe('import')
    expect(importAction(preview({ unrecognized: 1 }))).toBe('later')
    // Quem já tinha a bolsa importa o mesmo arquivo de novo só pela renda fixa.
    const onlyPapers = preview({ existing: 9, fixed_income: { new: 2, existing: 0, reported: 0, lines: [] } })
    expect([importAction(onlyPapers), newEntries(onlyPapers)]).toEqual(['import', 2])
    expect(importAction(preview({ files: [{ file_name: 'p', ignored: 0, rejected: [], report_type: 'position' }] }))).toBe('check')
    expect(importAction(preview({}))).toBe('nothing')
    const fund = { fund_name: 'FUNDO FICTICIO', candidates: [], new: 0, existing: 2, is_new_balance: true }
    expect(importAction(preview({ funds: [fund] }))).toBe('import')
    expect(importAction(preview({ funds: [{ ...fund, is_new_balance: false }] }))).toBe('nothing')
  })
  it('soma por motivo o que ficou de fora em cada arquivo', () => {
    const file = (count: number) => ({ file_name: 'a', ignored: count, rejected: [], left_out: [{ reason: 'Troca de corretora', count, rows: [2] }] })
    const preview: ImportPreview = { files: [file(2), file(3)], new: 0, existing: 0, unrecognized: 0, lines: [], unrecognized_symbols: [] }
    expect(leftOutReasons(preview)).toEqual([{ reason: 'Troca de corretora', count: 5 }])
  })
})

describe('lançamento', () => {
  const asset = { symbol: 'HGLG11', name: 'Pátria Log', asset_class: 'fii' as const }
  const state = (over: Partial<EntryState> = {}): EntryState => ({ kind: 'buy', asset, quantity: '10', price: '158,40', date: '2026-12-30', costs: '4,90', ...over })
  const errors = (over: Partial<EntryState>) => entrySchema(over.kind ?? 'buy', '2026-12-30').safeParse(state(over)).error?.issues.map(issue => issue.path[0]) ?? []

  it('confere os campos', () => {
    expect(errors({})).toEqual([])
    expect(errors({ asset: null, quantity: '0', price: '', costs: 'x' })).toEqual(['asset', 'quantity', 'price', 'costs'])
    expect(errors({ date: '2026-12-31' })).toEqual(['date'])
    expect(errors({ kind: 'initial_position', price: '', date: '' })).toEqual([])
  })
  it('total soma a taxa na compra e desconta na venda', () => {
    expect(entryTotal(state())).toBeCloseTo(1588.9)
    expect(entryTotal(state({ kind: 'sell' }))).toBeCloseTo(1579.1)
    expect(entryTotal(state({ price: '' }))).toBeNull()
  })
  it('"já tenho" vai sem data, e corrigir mantém a que existia', () => {
    expect(toTransaction(state())).toEqual({ market: 'b3', symbol: 'HGLG11', kind: 'buy', quantity: 10, price: 158.4, costs: 4.9, trade_date: '2026-12-30' })
    const held = state({ kind: 'initial_position', price: '', date: '2026-01-05' })
    expect(toTransaction(held)).toMatchObject({ price: null, trade_date: null })
    expect(toTransaction(held, true).trade_date).toBe('2026-01-05')
    const row: Transaction = { id: '1', symbol: 'HGLG11', kind: 'buy', trade_date: '2026-11-20', quantity: 1500, price: 31.8, costs: 0, source: 'manual' }
    expect(entryFrom(row, asset)).toEqual({ kind: 'buy', asset, quantity: '1500', price: '31,80', date: '2026-11-20', costs: '' })
    expect(emptyEntry(new Date('2026-12-31T01:00:00Z')).date).toBe('2026-12-30')
  })
})

describe('gráficos', () => {
  const points = Array.from({ length: 40 }, (_, i) => ({ date: new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10), portfolio_pct: i / 4, cdi_pct: i / 4.1, ibov_pct: null }))
  it('marcas redondas e textos sem sobrepor', () => {
    expect(niceTicks(-11, 14, 5)).toEqual([-10, -5, 0, 5, 10])
    expect(spreadLabels([100, 90, 10], 34, 300)).toEqual([124, 90, 10])
    expect(spreadLabels([290, 295], 34, 300)).toEqual([266, 300])
  })
  it('série sem dado some, e o ponteiro acha a sessão', () => {
    const chart = performanceChart(points, 800, 300)
    expect(chart.lines.map(line => line.key)).toEqual(['portfolio_pct', 'cdi_pct'])
    expect([chart.indexAt(-50), chart.indexAt(chart.x(20)), chart.indexAt(9999)]).toEqual([0, 20, 39])
    expect(chart.dates.map(date => date.text)).toEqual(['jan', 'fev'])
  })
  it('período longo usa anos no eixo e fim de mês na tabela', () => {
    const dates = Array.from({ length: 24 }, (_, i) => `${2025 + Math.floor(i / 12)}-${String(i % 12 + 1).padStart(2, '0')}-10`)
    expect(dateLabels(dates, i => i * 30).map(label => label.text)).toEqual(['2025', '2026'])
    expect(tableRows(points)).toHaveLength(40)
    expect(tableRows(points, 10).map(row => row.date)).toEqual(['2026-02-09', '2026-01-31'])
  })
  it('colunas: só os dois maiores meses levam número', () => {
    const { columns, indexAt } = monthColumns([10, 50, 0, 40, 5, 5, 5, 5, 5, 5, 5, 5], 500, 220)
    expect(columns.filter(column => column.labelled).map(column => column.value)).toEqual([50, 40])
    expect(indexAt(columns[3]!.center)).toBe(3)
  })
})
