import type { SaleLeftOut, SalesGroup, SalesMonth, SalesReminder, SalesTax } from '~/types/portfolio'
import type { WealthClass } from './asset-class'
import { dayOf } from './br-format'
import { formatNumber } from './format'
import { monthName } from './next-step'
import type { TextPart } from './text-parts'

/** Vendas do mês (Design.md, seção 8). Nada aqui calcula imposto nem quanto falta para o limite. */

/** Página oficial da Receita sobre o ReVar, que faz a conta e emite o DARF. */
export const REVAR_URL = 'https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/manual'

/** "Já resolvi" no lembrete: de quem é e de qual mês, só neste aparelho. */
export const SALES_RESOLVED_KEY = 'ic:sales-resolved'

const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)
const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`

/** `Novembro de 2026`, sempre com o ano. */
export function monthTitle(month: string): string {
  return capitalize(monthName(month, new Date(0)))
}

/** Mês que veio pela URL (`?mes=2026-11`): formato certo e não no futuro. */
export function parseMonth(value: unknown, now = new Date()): string | null {
  if (typeof value !== 'string' || !/^(199\d|20\d\d)-(0[1-9]|1[0-2])$/.test(value)) return null
  return value <= dayOf(now).slice(0, 7) ? value : null
}

const group = (month: SalesMonth, name: SalesGroup['group']) => month.groups.find(item => item.group === name)

export function hasSales(month: SalesMonth): boolean {
  return month.groups.some(item => item.sales_count > 0) || month.not_calculated.length > 0
}

export interface ResultRow {
  key: 'stock' | 'other' | 'common' | 'fii'
  label: string
  sales: number
  count: number
  calculated: number
  /** `null`: não calculado, que é diferente de zero. */
  result: number | null
  lossesUsed: number
  gainAfterLosses: number
}

/**
 * Uma linha por conta que teve venda. O ganho com ações dentro do limite fica em linha própria,
 * porque não entra no grupo nem gasta prejuízo.
 */
export function resultRows(month: SalesMonth): ResultRow[] {
  const rows: ResultRow[] = []
  const common = group(month, 'common')
  if (common?.sales_count) {
    const stocks = month.stock_sales_count
    const others = common.sales_count - stocks
    const exempt = month.gain_within_limit > 0
    if (exempt) {
      rows.push({
        key: 'stock', label: 'Ações', sales: month.stock_sales, count: stocks, calculated: month.stock_calculated_count,
        result: month.stock_result ?? null, lossesUsed: 0, gainAfterLosses: 0,
      })
    }
    if (!exempt || others) {
      rows.push({
        key: exempt || !stocks ? 'other' : others ? 'common' : 'stock',
        label: exempt || !stocks ? 'ETFs e BDRs' : others ? 'Ações, ETFs e BDRs' : 'Ações',
        sales: exempt ? common.sales - month.stock_sales : common.sales,
        count: exempt ? others : common.sales_count,
        calculated: exempt ? common.calculated_count - month.stock_calculated_count : common.calculated_count,
        result: common.result ?? null,
        lossesUsed: common.losses_used,
        gainAfterLosses: common.gain_after_losses,
      })
    }
  }
  const fii = group(month, 'fii')
  if (fii?.sales_count) {
    rows.push({
      key: 'fii', label: 'FIIs', sales: fii.sales, count: fii.sales_count, calculated: fii.calculated_count,
      result: fii.result ?? null, lossesUsed: fii.losses_used, gainAfterLosses: fii.gain_after_losses,
    })
  }
  return rows
}

/** Quadradinho de cada conta. */
export const ROW_TILE: Record<ResultRow['key'], { code: string, assetClass: WealthClass }> = {
  stock: { code: 'Ações', assetClass: 'stock' },
  other: { code: 'ETFs', assetClass: 'etf' },
  common: { code: 'Bolsa', assetClass: 'stock' },
  fii: { code: 'FIIs', assetClass: 'fii' },
}

/** `3 vendas` ou, com venda fora da conta, `6 vendas, 4 na conta`. */
export function countText(row: Pick<ResultRow, 'count' | 'calculated'>): string {
  const sales = plural(row.count, 'venda', 'vendas')
  if (row.calculated === row.count) return sales
  return `${sales}, ${row.calculated || 'nenhuma'} na conta`
}

export const limitLabel = (month: SalesMonth) => (month.is_within_limit ? 'Dentro do limite' : 'Acima do limite')

/** A resposta da tela: `Você vendeu R$ 4.210,00 em ações até agora, em dezembro`. */
export function salesHeadline(month: SalesMonth, now = new Date()): TextPart[] {
  const name = monthName(month.month, now)
  const when = month.is_closed ? ` em ${name}` : ` até agora, em ${name}`
  if (month.stock_sales_count) return ['Você vendeu ', { money: month.stock_sales }, ` em ações${when}`]

  const rows = resultRows(month)
  if (rows.length) {
    return ['Você vendeu ', ...rows.flatMap((row, i): TextPart[] => [i ? ' e ' : '', { money: row.sales }, ` em ${row.label}`]), when]
  }
  return [month.not_calculated.length ? `Não reconhecemos o que você vendeu em ${name}` : `Nenhuma venda em ${name}`]
}

/** Largura da barra e posição do limite, em %. Acima do limite, a escala cresce para caber tudo. */
export function limitBar(sold: number, limit: number): { sold: number, limit: number | null } {
  if (sold <= limit) return { sold: limit ? sold / limit * 100 : 0, limit: null }
  const scale = sold * 1.04
  return { sold: sold / scale * 100, limit: limit / scale * 100 }
}

/** Regra geral, com o limite que vem do servidor. */
export function limitRule(limit: number): string {
  const amount = limit % 1000 === 0 ? `R$\u00a0${formatNumber(limit / 1000, 0)} mil` : `R$\u00a0${formatNumber(limit, 2)}`
  return `Regra geral: até ${amount} vendidos em ações no mês, o ganho com ações é isento. Conta o total vendido, não o lucro. ETFs, BDRs e FIIs não têm essa isenção.`
}

export const WARNING_TEXT: Record<SalesMonth['warnings'][number], string> = {
  bonus_without_cost: 'O ganho pode estar maior que o real: uma bonificação está sem valor.',
  etf_type_unknown: 'Se o ETF for de renda fixa, a regra é outra.',
}

/** Por que a venda ficou fora do resultado e, quando a pessoa pode resolver, onde. */
export function leftOutReason(sale: SaleLeftOut): { text: string, action?: { label: string, to: string } } {
  switch (sale.reason) {
    case 'possible_day_trade':
      return { text: 'Compra e venda no mesmo dia: possível day trade' }
    case 'unknown_cost':
      return { text: 'Não sabemos o preço de compra.', action: { label: 'Lançar a compra', to: `/carteira/lancar?market=b3&symbol=${encodeURIComponent(sale.symbol)}` } }
    case 'missing_history':
      return { text: 'Você vendeu mais do que as compras que conhecemos.', action: { label: 'Importar um período maior', to: '/carteira/importar' } }
    case 'unit':
      return { text: 'É uma unit, que reúne mais de uma ação. Não achamos regra oficial que diga se ela conta para o limite.' }
    case 'unknown_asset':
      return { text: 'Não reconhecemos este código, então a venda não entrou em nenhum total.', action: { label: 'Dizer qual é o código', to: '/carteira/conferir' } }
    default:
      return { text: 'Não conseguimos calcular esta venda.' }
  }
}

/** Onde as vendas fora do resultado entraram. As de código desconhecido não estão em total nenhum. */
export function leftOutNote(sales: readonly SaleLeftOut[]): string {
  const known = sales.filter(sale => sale.reason !== 'unknown_asset').length
  if (!known) return ''
  if (known < sales.length) return known === 1 ? 'A outra está no total vendido, mas não no resultado.' : 'As outras estão no total vendido, mas não no resultado.'
  return known === 1 ? 'Está no total vendido, mas não no resultado.' : 'Estão no total vendido, mas não no resultado.'
}

/** `Novembro teve ganho acima do limite` · `Novembro teve ganho com ETFs, BDRs e FIIs`. */
export function reminderTitle(reminder: SalesReminder, now = new Date()): string {
  const common = reminder.groups.includes('common')
  const fii = reminder.groups.includes('fii')
  const what = common && reminder.has_gain_above_limit
    ? `ganho acima do limite${fii ? ' e ganho com FIIs' : ''}`
    : `ganho com ${common && fii ? 'ETFs, BDRs e FIIs' : common ? 'ETFs e BDRs' : 'FIIs'}`
  return `${capitalize(monthName(reminder.month, now))} teve ${what}`
}

/** O mês pedido; sem ele, o do lembrete; sem lembrete, o mais recente. */
export function pickMonth(data: SalesTax, wanted: string | null, reminderMonth: string | null): SalesMonth | null {
  const find = (key: string | null) => data.months.find(item => item.month === key)
  return find(wanted) ?? find(reminderMonth) ?? data.months.at(-1) ?? null
}

/** Meses das setas. Na virada do ano, pula para o ano mais próximo que teve venda. */
export function monthsAround(data: SalesTax, month: string): { previous: string | null, next: string | null } {
  const at = data.months.findIndex(item => item.month === month)
  const currentYear = Number(data.as_of.slice(0, 4))
  const before = data.years_with_sales.filter(year => year < data.year)
  const after = [...data.years_with_sales, currentYear].filter(year => year > data.year)
  return {
    previous: data.months[at - 1]?.month ?? (before.length ? `${Math.max(...before)}-12` : null),
    next: data.months[at + 1]?.month ?? (after.length ? `${Math.min(...after)}-01` : null),
  }
}

/** Os outros meses do ano com venda, do mais recente para o mais antigo. */
export function otherMonths(data: SalesTax, month: string): SalesMonth[] {
  return data.months.filter(item => item.month !== month && hasSales(item)).reverse()
}
