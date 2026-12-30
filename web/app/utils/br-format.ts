/**
 * Dinheiro, porcentagem e datas como o Design.md pede (seções 6 e 10).
 * Tudo puro: a data de "agora" entra por parâmetro, e o horário é sempre o de Brasília.
 */
import { formatNumber, priceDecimals } from './format'

export type Currency = 'BRL' | 'USD'

const NBSP = '\u00a0'
const TIME_ZONE = 'America/Sao_Paulo'
const SYMBOL: Record<Currency, string> = { BRL: 'R$', USD: 'US$' }
const WEEKDAYS = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado']

export const HIDDEN = '••••'
export const NO_DATA = 'Sem dado'

/** A API manda USDT para cripto; na tela é dólar. */
export function currencyOf(code: string | null | undefined): Currency {
  return code === 'BRL' ? 'BRL' : 'USD'
}

/** `R$ 1.234,56`, `−R$ 101,88`, `US$ 0,2310`. Abaixo de 1, mostra mais casas. */
export function formatMoney(value: number | null | undefined, opts: { currency?: Currency, sign?: boolean, decimals?: number } = {}): string {
  if (value === null || value === undefined || Number.isNaN(value)) return NO_DATA
  const { currency = 'BRL', sign = false } = opts
  const abs = Math.abs(value)
  const decimals = opts.decimals ?? (abs > 0 && abs < 1 ? priceDecimals(abs) : 2)
  const prefix = value < 0 ? '−' : sign && value > 0 ? '+' : ''
  return `${prefix}${SYMBOL[currency]}${NBSP}${formatNumber(abs, decimals)}`
}

export function hiddenMoney(currency: Currency = 'BRL'): string {
  return `${SYMBOL[currency]}${NBSP}${HIDDEN}`
}

/** Nível, sem sinal de mais: `19,8%`. Para variação, use `formatPercent`. */
export function formatShare(value: number | null | undefined, decimals = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return NO_DATA
  return `${formatNumber(value, decimals)}%`
}

/** O que o leitor de tela diz no lugar da seta: "alta de 1,12%". */
export function spokenChange(value: number, text: string): string {
  const plain = text.replace(/^[+−]/, '')
  if (value === 0) return `sem variação, ${plain}`
  return `${value > 0 ? 'alta' : 'queda'} de ${plain}`
}

// ---------- Datas ----------

/** Dia no calendário de Brasília, `2026-12-29`. Data de pregão (sem hora) passa como veio. */
export function dayOf(value: string | Date): string {
  if (typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value)) return value
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('en-CA', { timeZone: TIME_ZONE }).format(date)
}

export function daysBetween(from: string, to: string): number {
  return Math.round((Date.parse(to) - Date.parse(from)) / 86_400_000)
}

/** `29/12`; com ano quando não é o corrente: `29/12/2025`. */
export function formatDay(value: string | Date, now = new Date()): string {
  const [year, month, day] = dayOf(value).split('-')
  if (!day) return NO_DATA
  return year === dayOf(now).slice(0, 4) ? `${day}/${month}` : `${day}/${month}/${year}`
}

/** `04/01` também na virada do ano: o ano só entra a mais de dez meses, onde o dia e o mês confundem. */
export function formatNearDay(value: string | Date, now = new Date()): string {
  const day = dayOf(value)
  return Math.abs(daysBetween(day, dayOf(now))) > 300 ? formatDay(day, now) : formatDay(day, new Date(`${day}T15:00:00Z`))
}

/** `09:12`, horário de Brasília. */
export function formatTime(value: string | Date): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return NO_DATA
  return new Intl.DateTimeFormat('pt-BR', { timeZone: TIME_ZONE, hour: '2-digit', minute: '2-digit' }).format(date)
}

/** `hoje`, `ontem`, `sexta` (até 6 dias atrás) ou vazio. */
export function relativeDay(value: string | Date, now = new Date()): string {
  const day = dayOf(value)
  if (!day) return ''
  const diff = daysBetween(day, dayOf(now))
  if (diff === 0) return 'hoje'
  if (diff === 1) return 'ontem'
  if (diff > 1 && diff < 7) return WEEKDAYS[new Date(day).getUTCDay()] ?? ''
  return ''
}

/** Preços do fechamento de ontem, 29/12 · de sexta, 08/01 · de 23/12. */
export function closingLabel(tradeDate: string, now = new Date()): string {
  const relative = relativeDay(tradeDate, now)
  return `Preços do fechamento de ${relative ? `${relative}, ` : ''}${formatDay(tradeDate, now)}`
}

/** Embaixo de um preço ou de uma lista: `Fechamento de ontem, 29/12.` */
export function closedOn(tradeDate: string, now = new Date()): string {
  return `${closingLabel(tradeDate, now).replace('Preços do fechamento', 'Fechamento')}.`
}

/** Preços parados em 23/12, 2 pregões atrás. O valor pode ter mudado. */
export function staleLabel(tradeDate: string, sessionsBehind?: number | null, now = new Date()): string {
  const behind = sessionsBehind ? `, ${sessionsBehind} ${sessionsBehind === 1 ? 'pregão' : 'pregões'} atrás` : ''
  return `Preços parados em ${formatDay(tradeDate, now)}${behind}. O valor pode ter mudado.`
}

/** Atualizado hoje, 09:00 · Atualizado em 23/12, 09:00. */
export function updatedLabel(at: string, now = new Date()): string {
  const relative = relativeDay(at, now)
  const day = relative === 'hoje' || relative === 'ontem' ? relative : `em ${formatDay(at, now)}`
  return `Atualizado ${day}, ${formatTime(at)}`
}

/** Valores de 28/12, vistos ontem às 09:12. */
export function copyLabel(dataDate: string | null, seenAt: string, now = new Date()): string {
  const relative = relativeDay(seenAt, now)
  const seen = relative === 'hoje' || relative === 'ontem' ? relative : `em ${formatDay(seenAt, now)}`
  return `Valores ${dataDate ? `de ${formatDay(dataDate, now)}, ` : ''}vistos ${seen} às ${formatTime(seenAt)}.`
}

/** `em 2027` quando faltam mais de 10 meses: "30 dez" sozinho pareceria o deste ano. */
export function farYear(day: string | null | undefined, now = new Date()): string {
  return day && Date.parse(day) - now.getTime() > 300 * 86_400_000 ? `em ${day.slice(0, 4)}` : ''
}
