import type { AssetClass } from '~/types/api'
import type { Income, Position, Summary } from '~/types/portfolio'
import type { ChartColorName } from './chart-colors'
import { dayOf, formatDay } from './br-format'

export const MONTHS_SHORT = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

/** Carteira criada e ainda sem nada dentro mostra o mesmo convite de quem não tem carteira. */
export function isEmptyPortfolio(summary: Summary): boolean {
  return !summary.positions.length && !summary.last_transaction_date && !summary.open_issues.unrecognized.length
}

/** "hoje", "no último pregão" ou, com preço atrasado, "no pregão de 23/12". */
export function sessionPhrase(sessionDate: string, late: boolean, now = new Date()): string {
  if (sessionDate === dayOf(now)) return 'hoje'
  return late ? `no pregão de ${formatDay(sessionDate, now)}` : 'no último pregão'
}

const CLASSES: { key: AssetClass, label: string, color: ChartColorName }[] = [
  { key: 'stock', label: 'Ações', color: 'c1' },
  { key: 'fii', label: 'FIIs', color: 'c2' },
  { key: 'etf', label: 'ETFs', color: 'c3' },
  { key: 'bdr', label: 'BDRs', color: 'c4' },
  { key: 'crypto', label: 'Cripto', color: 'axis' },
]

export const CLASS_LABEL = Object.fromEntries(CLASSES.map(c => [c.key, c.label])) as Record<AssetClass, string>

/** Divisão por tipo, em ordem fixa: a cor acompanha o tipo, não o tamanho. */
export function classWeights(positions: readonly Position[]) {
  return CLASSES
    .map(c => ({ ...c, weight: positions.filter(p => p.asset_class === c.key).reduce((sum, p) => sum + (p.weight_pct ?? 0), 0) }))
    .filter(c => c.weight > 0)
}

export type PositionSort = 'symbol' | 'quantity' | 'average_price' | 'price' | 'day_change_pct' | 'value' | 'result_pct' | 'weight_pct'

/** Quem não tem o dado fica no fim, nos dois sentidos. */
export function sortPositions(positions: readonly Position[], by: PositionSort, descending: boolean): Position[] {
  return [...positions].sort((a, b) => {
    const [x, y] = [a[by] ?? null, b[by] ?? null]
    if (x === null || y === null) return Number(x === null) - Number(y === null) || a.symbol.localeCompare(b.symbol)
    const order = typeof x === 'string' ? x.localeCompare(String(y)) : x - Number(y)
    return (descending ? -order : order) || a.symbol.localeCompare(b.symbol)
  })
}

export const INCOME_LABEL: Record<Income['kind'], string> = {
  dividend: 'Dividendo',
  jcp: 'JCP',
  fii_income: 'Rendimento',
  other: 'Provento',
}

/** Valor principal da linha e o "antes do imposto", que só aparece quando muda alguma coisa. */
export function incomeAmounts(row: Pick<Income, 'gross_amount' | 'net_amount'>): { main: number, beforeTax: number | null, unknownTax: boolean } {
  if (row.net_amount == null) return { main: row.gross_amount, beforeTax: null, unknownTax: true }
  return { main: row.net_amount, beforeTax: row.gross_amount - row.net_amount >= 0.01 ? row.gross_amount : null, unknownTax: false }
}

/** `14 jan`, para a coluna estreita da lista de proventos. */
export function dayAndMonth(day: string): string {
  const [, month, date] = day.split('-')
  return `${date} ${MONTHS_SHORT[Number(month) - 1] ?? ''}`
}

/** Pagamentos que entram em "Você vai receber" e os que ficam para depois ou ainda sem data. */
export function splitUpcoming(rows: readonly Income[], until: string): { soon: Income[], later: Income[] } {
  const isSoon = (row: Income) => !!row.payment_date && row.payment_date <= until
  return { soon: rows.filter(isSoon), later: rows.filter(row => !isSoon(row)) }
}

/** O que dizer sobre imposto embaixo de um total. */
export function taxNote(rows: readonly Income[]): string {
  if (rows.some(row => row.tax_status === 'unknown')) return 'Parte dos valores está antes do imposto.'
  if (rows.some(row => row.tax_status === 'estimated' && incomeAmounts(row).beforeTax !== null)) return 'Imposto já descontado, por estimativa.'
  if (rows.some(row => row.tax_status === 'reported')) return 'Valores informados pela B3, já com o imposto descontado.'
  return ''
}

/** Recebidos mês a mês no ano corrente ou, se ele ainda não tem nada, no último ano com pagamento. */
export function incomeYear(byMonth: readonly { month: string, amount: number }[], currentYear: number) {
  const years = byMonth.map(row => Number(row.month.slice(0, 4)))
  const year = years.includes(currentYear) || !years.length ? currentYear : Math.max(...years)
  const months = Array.from({ length: 12 }, (_, i) => {
    const key = `${year}-${String(i + 1).padStart(2, '0')}`
    return byMonth.find(row => row.month === key)?.amount ?? 0
  })
  return { year, months, total: months.reduce((sum, amount) => sum + amount, 0) }
}

const KIND_LABEL: Record<string, string> = {
  buy: 'Compra',
  sell: 'Venda',
  initial_position: 'Posição informada',
  adjustment: 'Ajuste',
  split: 'Desdobramento',
  reverse_split: 'Grupamento',
  bonus: 'Bonificação',
  dividend: 'Dividendo',
  jcp: 'JCP',
  income: 'Rendimento',
  amortization: 'Amortização',
  reimbursement: 'Reembolso',
}

export function transactionLabel(kind: string): string {
  return KIND_LABEL[kind] ?? 'Lançamento'
}
