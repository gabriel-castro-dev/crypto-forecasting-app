import type { Summary, Upcoming, Wealth, WealthDay, WealthMonth, WealthYear } from '~/types/portfolio'
import type { MonthBar } from './bars'
import { dayOf, farYear, formatDay, formatMoney, relativeDay } from './br-format'
import { formatNumber } from './format'
import { monthName } from './next-step'
import type { TextPart } from './text-parts'

/** Contas e frases do Início (Design.md, seções 6 e 10). Tudo sai da resposta da API. */

/** `A`, `A e B`, `A, B e mais 2`. */
export function joinNames(names: readonly string[], limit = 3): string {
  const shown = names.length > limit ? [...names.slice(0, limit - 1), `mais ${names.length - limit + 1}`] : [...names]
  const last = shown.pop() ?? ''
  return shown.length ? `${shown.join(', ')} e ${last}` : last
}

/** `+2,1%`, sem sinal quando arredonda para zero. */
export function roundPercent(value: number, decimals = 1): string {
  const rounded = Number(value.toFixed(decimals)) || 0
  return `${formatNumber(rounded, decimals, { sign: true })}%`
}

const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

/** Carteira criada e ainda vazia mostra o convite. Classe que não pôde ser lida não conta como vazia. */
export function isEmptyWealth(wealth: Wealth): boolean {
  return !wealth.classes.length && !wealth.incomplete.length && !wealth.unavailable_classes.length && !wealth.started_on
}

// ---------- Último pregão ----------

type DayMove = Pick<WealthDay, 'change'> & { items: readonly Pick<WealthDay['items'][number], 'symbol' | 'change'>[] }

/**
 * Quem puxou e quem segurou o valor no pregão, com os até três papéis que mais pesaram. Quem puxou
 * aparece sempre, mesmo que os maiores movimentos sejam do lado contrário.
 */
export function dayPull(day: DayMove): { pulled: string, held: string } {
  const rises = day.change > 0
  const heaviest = day.items.filter(item => item.change).sort((a, b) => Math.abs(b.change) - Math.abs(a.change))
  const leader = heaviest.find(item => (item.change > 0) === rises)
  if (!day.change || !leader) return { pulled: '', held: '' }
  const shown = [leader, ...heaviest.filter(item => item !== leader).slice(0, 2)]
  const side = (same: boolean) => heaviest.filter(item => shown.includes(item) && ((item.change > 0) === rises) === same).map(item => item.symbol)
  const [pulled, held] = [side(true), side(false)]
  return {
    pulled: `${joinNames(pulled)} ${pulled.length > 1 ? 'puxaram' : 'puxou'} para ${rises ? 'cima' : 'baixo'}`,
    held: held.length ? `${joinNames(held)} ${held.length > 1 ? 'seguraram' : 'segurou'}` : '',
  }
}

/** Por que o valor mudou: "ITUB4 puxou para cima; PETR4 e WEGE3 seguraram." */
export function dayReason(day: Pick<WealthDay, 'change' | 'items' | 'without_close'>): string {
  const [only, another] = day.items
  if (only && !another && !day.without_close.length) return `Só ${only.symbol} tem preço de bolsa.`
  const { pulled, held } = dayPull(day)
  return pulled && `${pulled}${held && `; ${held}`}.`
}

/** Fechamento que faltou no pregão: o papel não entrou na conta da variação. */
export function withoutCloseText(symbols: readonly string[]): string {
  return symbols.length ? `Sem fechamento de ${joinNames(symbols)} nesse pregão, fora desta variação.` : ''
}

/** O que mais mexeu, da maior alta à maior queda. Com menos de dois papéis, a lista não ajuda. */
export function movers(day: WealthDay | null | undefined, limit: number) {
  if (!day || day.items.length < 2) return []
  return [...day.items]
    .sort((a, b) => Math.abs(b.change) - Math.abs(a.change))
    .slice(0, limit)
    .sort((a, b) => b.change - a.change)
    .map(item => ({ symbol: item.symbol, assetClass: item.asset_class, value: item.change, pct: item.change_pct }))
}

const cents = (value: number) => Math.round(value * 100) / 100

/**
 * O topo com os preços do pregão em andamento. `live` é o `/summary` já com esses preços; o que não
 * é de bolsa continua no valor da API.
 */
export function withLivePrices(wealth: Wealth, closing: Summary | null, live: Summary | null): Pick<Wealth, 'total' | 'day'> {
  if (!closing || !live || live === closing || !live.session_date) return wealth
  const total = cents(wealth.total + live.total - closing.total)
  const change = live.day_change
  const before = total - (change ?? 0)
  return {
    total,
    day: change == null
      ? null
      : {
          session_date: live.session_date,
          previous_date: closing.session_date ?? live.session_date,
          change,
          change_pct: before > 0 ? change / before * 100 : null,
          items: live.positions.flatMap(({ symbol, name, asset_class, day_contribution, day_change_pct }) => (day_contribution == null || !asset_class
            ? []
            : [{ symbol, name, asset_class, change: day_contribution, change_pct: day_change_pct }])),
          without_close: [],
        },
  }
}

// ---------- Data dos valores ----------

/** `29/12`, `28 e 29/12`, `30/11 e 02/12`, `26 a 29/12`. */
export function daysText(days: readonly string[], now = new Date()): string {
  const sorted = [...new Set(days)].sort()
  const [first, last] = [sorted[0], sorted.at(-1)]
  if (!first || !last) return ''
  if (first === last) return formatDay(first, now)
  const start = first.slice(0, 7) === last.slice(0, 7) ? first.slice(8) : formatDay(first, now)
  return `${start} ${sorted.length > 2 ? 'a' : 'e'} ${formatDay(last, now)}`
}

const isOffExchange = (assetClass: string) => assetClass === 'fixed_income' || assetClass === 'fund'

/** Último fechamento entre os papéis de bolsa. */
export function exchangeDate(classes: Wealth['classes']): string | null {
  return classes.filter(row => !isOffExchange(row.asset_class)).map(row => row.value_date).sort().at(-1) ?? null
}

/** De quando é cada parte do total. `short` é a versão do celular. */
export function valueDates(wealth: Pick<Wealth, 'classes' | 'incomplete'>, opts: { short?: boolean, exchange?: string | null, now?: Date } = {}): string {
  const { short = false, now = new Date() } = opts
  const off = wealth.classes.filter(row => isOffExchange(row.asset_class))
  // Papel que vale pelo aplicado tem a data da aplicação: ele não diz de quando são os outros.
  const byCost = new Set(wealth.incomplete.filter(item => item.reason !== 'no_price').map(item => item.asset_class))
  // Nenhum papel tem valor de hoje: a data da aplicação não diz nada a quem lê.
  const allAtCost = off.length === 1 && off[0]!.asset_class === 'fixed_income'
    && wealth.incomplete.filter(item => item.asset_class === 'fixed_income' && item.reason !== 'no_price').length === off[0]!.items_count
  const offDays = daysText(off.flatMap(row => (byCost.has(row.asset_class) ? [row.value_date] : [row.oldest_value_date, row.value_date])), now)

  const parts: string[] = []
  const close = exchangeDate(wealth.classes)
  if (opts.exchange) parts.push(opts.exchange)
  else if (close) {
    const relative = short ? '' : relativeDay(close, now)
    parts.push(`Bolsa no fechamento de ${relative ? `${relative}, ` : ''}${formatDay(close, now)}.`)
  }
  if (allAtCost) parts.push('Renda fixa pelo valor aplicado.')
  else if (off.length) {
    const names = off.map(row => (row.asset_class === 'fund' ? 'fundos' : 'renda fixa')).sort().reverse()
    parts.push(short && parts.length ? `Resto: ${offDays}.` : `${capitalize(names.join(' e '))}: valores de ${offDays}.`)
  }
  return parts.join(' ')
}

/** Só papéis de bolsa: quem também tem CDB ou fundo precisa saber que eles não estão no total. */
export function onlyExchange(wealth: Pick<Wealth, 'classes' | 'incomplete' | 'unavailable_classes'>): boolean {
  return wealth.classes.length > 0 && !wealth.unavailable_classes.length
    && ![...wealth.classes, ...wealth.incomplete].some(row => isOffExchange(row.asset_class))
}

/** Pode faltar um fechamento? Só então vale perguntar à API: há dia útil inteiro depois do pregão. */
export function mayBeLate(sessionDate: string | null | undefined, now = new Date()): boolean {
  if (!sessionDate) return false
  const today = Date.parse(dayOf(now))
  for (let day = Date.parse(sessionDate) + 86_400_000; day < today; day += 86_400_000) {
    if (![0, 6].includes(new Date(day).getUTCDay())) return true
  }
  return false
}

// ---------- O que ficou fora do total ----------

/** Papéis sem preço: quais são e quanto foi aplicado neles. */
export function noPriceNotice(incomplete: Wealth['incomplete']): TextPart[] | null {
  const items = incomplete.filter(item => item.reason === 'no_price')
  if (!items.length) return null
  const names = joinNames(items.map(item => (isOffExchange(item.asset_class) ? item.name : item.key)))
  const many = items.length > 1
  const known = items.every(item => item.invested != null)
  const invested = items.reduce((sum, item) => sum + (item.invested ?? 0), 0)
  const start = `${names} ainda não ${many ? 'têm' : 'tem'} preço. `
  const end = ' O preço chega na manhã depois do próximo pregão.'
  return known
    ? [`${start}Os `, { money: invested }, ` que você aplicou estão fora do total.${end}`]
    : [`${start}${many ? 'Eles estão' : 'Ele está'} fora do total.${end}`]
}

export function unavailableNotice(classes: Wealth['unavailable_classes']): string | null {
  if (!classes.length) return null
  const names = classes.map(name => (name === 'fund' ? 'fundos' : 'renda fixa')).sort().reverse().join(' nem ')
  return `O total não conta ${names}: ${classes.length > 1 ? 'essas partes não estão disponíveis' : 'essa parte não está disponível'} agora.`
}

// ---------- Meses ----------

const existing = (months: Wealth['months']) => months.filter((month): month is WealthMonth => month.exists)

/** Quanto rendeu sobre o dinheiro que estava na carteira naquele mês. */
export function monthPercent(month: Pick<WealthMonth, 'earned' | 'previous_value' | 'contributions'>): number | null {
  const base = month.previous_value + Math.max(month.contributions, 0)
  return base > 0 ? month.earned / base * 100 : null
}

export function toMonthBars(months: Wealth['months']): MonthBar[] {
  return months.map(month => (month.exists
    ? { month: month.month, value: month.earned, total: month.value, pct: monthPercent(month) }
    : { month: month.month, value: null, total: null, pct: null }))
}

export function startNote(wealth: Pick<Wealth, 'months' | 'started_on'>, now = new Date()): string {
  if (wealth.months[0]?.exists !== false || !wealth.started_on) return ''
  return `Sua carteira começou em ${monthName(wealth.started_on, now)}.`
}

/** A nota embaixo das barras. `shown` é quantos meses estão na tela. */
export function monthsNote(wealth: Pick<Wealth, 'months' | 'history_left_out' | 'started_on'>, opts: { hidden: boolean, shown: number, now?: Date }): string {
  const { hidden, shown, now = new Date() } = opts
  const months = existing(wealth.months.slice(-shown))
  const last = months.at(-1)
  // Um mês vazio só não tem largura para a frase: ela cobriria o número da barra vizinha.
  const start = shown - months.length === 1 ? startNote(wealth, now) : ''
  const notes = [...(start ? [start] : []), 'Com os proventos recebidos.', hidden ? 'Em porcentagem, porque os valores estão ocultos.' : 'Embaixo de cada mês, o valor da carteira em mil reais.']
  if (last?.is_partial) notes.push(`${capitalize(monthName(last.month, now))} vai até ${last.until === dayOf(now) ? 'hoje' : formatDay(last.until, now)}.`)
  const estimated = months.filter(month => month.is_estimated)
  if (estimated.length) notes.push(`Preço aproximado em ${joinNames(estimated.map(month => monthName(month.month, now)))}.`)
  if (wealth.history_left_out.length) notes.push(`Sem o histórico de ${joinNames(wealth.history_left_out)}.`)
  return notes.join(' ')
}

// ---------- O ano em uma conta ----------

export interface YearTerm {
  key: 'start' | 'contributions' | 'earned' | 'income'
  operator: '+' | '−'
  /** Sempre positivo: o sinal está em `operator`. */
  value: number
  label: string
}

/** Valor em 31/12 + o que colocou + o que rendeu − proventos = hoje. O que é zero some. */
export function yearTerms(year: WealthYear): YearTerm[] {
  const { previous_value: start, contributions, earned, income } = year
  const terms: YearTerm[] = [
    { key: 'start', operator: '+', value: start, label: `em 31/12/${year.year - 1}` },
    contributions < 0
      ? { key: 'contributions', operator: '−', value: -contributions, label: 'que você tirou' }
      : { key: 'contributions', operator: '+', value: contributions, label: year.has_informed_positions ? 'que entrou na carteira' : 'que você colocou' },
    earned < 0
      ? { key: 'earned', operator: '−', value: -earned, label: 'que o dinheiro perdeu' }
      : { key: 'earned', operator: '+', value: earned, label: 'que o dinheiro rendeu' },
    { key: 'income', operator: '−', value: income, label: 'de proventos, já na sua conta' },
  ]
  return terms.filter(term => term.key === 'earned' || term.value > 0)
}

/** O ano inclui o que já saiu da carteira, e o resultado da Carteira não: sem dizer, os dois parecem brigar. */
export function soldSentence(wealth: Pick<Wealth, 'year' | 'result'>): string {
  if (!wealth.year || wealth.result == null || wealth.year.previous_value) return ''
  const { earned, income } = wealth.year
  return Math.abs(earned - income - wealth.result) >= 1 ? 'Conta também o que você já vendeu ou resgatou.' : ''
}

/** Reais inteiros, menos quando a conta é tão pequena que o arredondamento apareceria. */
export const yearDecimals = (year: Pick<WealthYear, 'value'>) => (Math.abs(year.value) < 1000 ? 2 : 0)

export function cdiSentence(year: Pick<WealthYear, 'cdi' | 'income_has_gross'>): string {
  const { cdi } = year
  const gross = year.income_has_gross ? ' Parte dos proventos está antes do imposto.' : ''
  if (!cdi) return gross.trim()
  const difference = Math.round(Math.abs(cdi.difference))
  const comparison = difference
    ? `${formatMoney(difference, { decimals: 0 })} a ${cdi.difference < 0 ? 'mais' : 'menos'}`
    : 'quase o mesmo'
  return `Os mesmos depósitos, a 100% do CDI, teriam rendido cerca de ${formatMoney(cdi.earned, { decimals: 0 })}: ${comparison}, antes do imposto.${gross}`
}

// ---------- Vai cair na conta ----------

const UPCOMING_LABEL: Record<Upcoming['kind'], string> = {
  dividend: 'dividendo', jcp: 'JCP', fii_income: 'rendimento', other: 'provento', maturity: 'vencimento',
}

export function upcomingRow(item: Upcoming, now = new Date()) {
  const isMaturity = item.kind === 'maturity'
  const notes = [UPCOMING_LABEL[item.kind]]
  const isWorthToday = item.basis === 'current_value'
  if (!isWorthToday) {
    if (item.basis === 'estimated') notes.push('estimado')
    if (item.tax === 'deducted') notes.push('sem o imposto')
    if (item.tax === 'unknown') notes.push('antes do imposto')
  }
  const year = farYear(item.date, now)
  if (year) notes.push(year)
  return {
    id: `${item.key}:${item.kind}:${item.date ?? ''}`,
    title: isMaturity ? item.name : item.key,
    note: notes.join(', '),
    amount: item.amount,
    /** Taxa desconhecida: é o valor de hoje, e não o que vai cair. */
    isWorthToday,
    // Vencimento é estimativa: centavos dariam uma precisão que ela não tem.
    decimals: isMaturity ? 0 : 2,
    date: item.date ?? null,
    assetClass: item.asset_class,
  }
}
