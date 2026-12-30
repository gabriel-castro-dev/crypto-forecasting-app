import type { Fund, Paper, Position, Summary } from '~/types/portfolio'
import type { WealthClass } from './asset-class'
import { assetName } from './asset-name'
import { dayOf, formatDay, relativeDay } from './br-format'
import { decimalsOf } from './br-number'
import { needsRate } from './fixed-income'
import { formatNumber } from './format'
import { fundTitle } from './funds'
import type { GroupedRow, RowGroup } from './grouped-table'
import type { TextPart } from './text-parts'

/** Tudo que a pessoa tem, junto: bolsa, renda fixa e fundos na mesma lista. */
export type HoldingSource
  = | { kind: 'exchange', position: Position }
    | { kind: 'paper', paper: Paper }
    | { kind: 'fund', fund: Fund }

export interface Holding extends GroupedRow {
  assetClass: WealthClass
  /** Nome inteiro, no topo da ficha: "LCI Banco Litoral". */
  fullName: string
  invested: number | null
  /** `null`: sem preço, fora do total. */
  value: number | null
  result: number | null
  resultPct: number | null
  /** Só bolsa. */
  day?: number | null
  /** Peso em tudo que a pessoa tem, não só na bolsa. */
  weight: number | null
  /** `at_cost`: vale o aplicado. `no_rate`: idem, e a pessoa pode informar a taxa. */
  state: 'no_price' | 'no_rate' | 'at_cost' | null
  source: HoldingSource
}

export interface Totals {
  value: number
  /** Só do que tem valor e custo conhecidos, para a conta fechar com o resultado. */
  invested: number
  result: number | null
  resultPct: number | null
}

const cents = (value: number) => Math.round(value * 100) / 100
/** Preço ou cota: até quatro casas, e nunca menos de duas. */
const price = (value: number, most = 4) => formatNumber(value, decimalsOf(Number(value.toFixed(most)), 2))
const shortDay = (day: string) => `${day.slice(8, 10)}/${day.slice(5, 7)}`

function fromPosition(position: Position): Omit<Holding, 'weight'> {
  const { quantity, value = null } = position
  const units: TextPart[] = position.price == null
    ? [{ units: quantity }, quantity === 1 ? ' unidade' : ' unidades']
    : [{ units: quantity }, ` × ${price(position.price)}`]
  const name = assetName(position.symbol, position.name)
  return {
    key: position.symbol,
    title: position.symbol,
    fullName: position.symbol,
    detail: [...(name ? [`${name}, `] : []), ...units],
    assetClass: position.asset_class,
    invested: position.invested ?? null,
    value,
    result: position.result ?? null,
    resultPct: position.result_pct ?? null,
    day: position.day_change_pct ?? null,
    state: value === null ? 'no_price' : null,
    source: { kind: 'exchange', position },
  }
}

function fromPaper(paper: Paper): Omit<Holding, 'weight'> {
  // "CDB Banco Serrano" → "CDB" em cima e o emissor embaixo.
  const issuer = paper.issuer ?? ''
  const title = issuer && paper.name.endsWith(issuer) ? paper.name.slice(0, -issuer.length).trim() || paper.name : paper.name
  const owner = paper.kind === 'treasury' ? 'Tesouro Nacional' : issuer
  const due = paper.maturity_date ? `${paper.is_matured ? 'venceu' : 'vence'} ${fullDay(paper.maturity_date)}` : 'vencimento não informado'
  const text = [owner, due].filter(Boolean).join(', ')
  return {
    key: paper.code,
    title,
    fullName: paper.name,
    detail: text.charAt(0).toUpperCase() + text.slice(1),
    assetClass: 'fixed_income',
    invested: paper.invested ?? null,
    value: paper.value,
    result: paper.gain ?? null,
    resultPct: paper.gain_pct ?? null,
    state: needsRate(paper) ? 'no_rate' : paper.basis === 'cost' ? 'at_cost' : null,
    source: { kind: 'paper', paper },
  }
}

function fromFund(fund: Fund): Omit<Holding, 'weight'> {
  const title = fundTitle(fund.statement_name)
  const atCost = fund.value_basis === 'cost'
  return {
    key: fund.key,
    title,
    fullName: title,
    detail: fund.units != null && fund.quota != null
      ? [{ units: Number(fund.units.toFixed(3)) }, ` cotas × ${price(fund.quota)} em ${shortDay(fund.value_date)}`]
      : 'Esperando a cota do fundo',
    assetClass: 'fund',
    invested: fund.invested ?? null,
    value: fund.gross,
    result: atCost ? null : fund.result ?? null,
    resultPct: atCost ? null : fund.result_pct ?? null,
    state: atCost ? 'at_cost' : null,
    source: { kind: 'fund', fund },
  }
}

const byValue = (a: { value: number | null }, b: { value: number | null }) => (b.value ?? -1) - (a.value ?? -1)

/** Linhas com o peso no total, da maior para a menor. O que não tem preço fica no fim. */
export function holdingsOf(parts: { positions?: readonly Position[], papers?: readonly Paper[], funds?: readonly Fund[] }): Holding[] {
  const rows = [...(parts.positions ?? []).map(fromPosition), ...(parts.papers ?? []).map(fromPaper), ...(parts.funds ?? []).map(fromFund)]
  const total = rows.reduce((sum, row) => sum + (row.value ?? 0), 0)
  return rows.map(row => ({ ...row, weight: row.value === null || !total ? null : row.value / total * 100 })).sort(byValue)
}

export function totalsOf(rows: readonly Pick<Holding, 'value' | 'invested' | 'result'>[]): Totals {
  const known = rows.filter(row => row.value !== null && row.invested !== null)
  const invested = cents(known.reduce((sum, row) => sum + row.invested!, 0))
  const result = known.some(row => row.result !== null) ? cents(known.reduce((sum, row) => sum + row.value! - row.invested!, 0)) : null
  return {
    value: cents(rows.reduce((sum, row) => sum + (row.value ?? 0), 0)),
    invested,
    result,
    resultPct: result === null || !invested ? null : result / invested * 100,
  }
}

export type HoldingGroup = RowGroup<Holding> & { resultPct: number | null }

export function groupHoldings(rows: readonly Holding[]): HoldingGroup[] {
  const total = totalsOf(rows).value
  return [...new Set(rows.map(row => row.assetClass))].map((assetClass) => {
    const own = rows.filter(row => row.assetClass === assetClass)
    const { value, result, resultPct } = totalsOf(own)
    const priced = own.some(row => row.value !== null)
    return { assetClass, rows: own, value: priced ? value : null, result, resultPct, weight: priced && total ? value / total * 100 : null }
  }).sort(byValue)
}

/** Variação do último pregão sobre tudo que a pessoa tem, em %. */
export function dayChangePct(summary: Pick<Summary, 'day_change'> | null, total: number): number | null {
  const change = summary?.day_change
  if (change == null || total - change <= 0) return null
  return change / (total - change) * 100
}

/** `14/06/2027`, sempre com o ano: vencimento costuma ser em outro. */
export function fullDay(day: string): string {
  return dayOf(day).split('-').reverse().join('/')
}

/** "28 e 29/12" · "10/06 a 29/12" · "29/12" */
function daysText(days: readonly string[]): string {
  const sorted = [...new Set(days)].sort()
  const [first, last] = [sorted[0]!, sorted.at(-1)!]
  if (sorted.length === 1) return shortDay(last)
  if (sorted.length > 2) return `${shortDay(first)} a ${shortDay(last)}`
  return `${first.slice(0, 7) === last.slice(0, 7) ? first.slice(8, 10) : shortDay(first)} e ${shortDay(last)}`
}

/** De quando são os valores (Design.md, seção 10): frase do computador e a do celular. */
export function valueDates(rows: readonly Holding[], sessionDate: string | null, now = new Date()): { long: string, short: string } {
  const held = rows.flatMap(({ source }) => (source.kind === 'paper' ? [source.paper] : []))
  // Papel que vale pelo aplicado tem a data da aplicação: ela não diz de quando é o valor.
  const papers = held.filter(paper => paper.basis !== 'cost').map(paper => paper.value_date)
  const funds = rows.flatMap(({ source }) => (source.kind === 'fund' ? source.fund.value_date : []))
  const others = [...papers, ...funds]
  const long: string[] = []
  const short: string[] = []
  if (sessionDate && rows.some(row => row.source.kind === 'exchange')) {
    const relative = relativeDay(sessionDate, now)
    long.push(`Bolsa no fechamento de ${relative ? `${relative}, ` : ''}${formatDay(sessionDate, now)}.`)
    short.push(`Bolsa no fechamento de ${shortDay(sessionDate)}.`)
  }
  if (others.length) {
    const what = papers.length && funds.length ? 'Renda fixa e fundos' : papers.length ? 'Renda fixa' : 'Fundos'
    const days = daysText(others)
    long.push(`${what}: ${days.includes(' ') ? 'valores' : 'valor'} de ${days}.`)
    short.push(`${short.length ? 'Resto' : what}: ${days}.`)
  }
  if (held.length && !papers.length) {
    long.push('Renda fixa pelo valor aplicado.')
    short.push('Renda fixa pelo aplicado.')
  }
  return { long: long.join(' '), short: short.join(' ') }
}
