import type { components } from '~/types/openapi'
import type { Position, Summary } from '~/types/portfolio'
import { dayOf, formatDay, formatTime, relativeDay } from './br-format'

/** Preço atual de um ativo, com a hora do negócio. Nada disto é guardado. */
export interface LivePrice {
  price: number
  /** Em pontos: contra o fechamento anterior na B3, em 24 horas em cripto. */
  changePct: number | null
  previousClose: number | null
  /** Pregão do negócio, `AAAA-MM-DD`. */
  day: string
  at: string
}
export type LivePrices = Readonly<Record<string, LivePrice>>

type Quotes = components['schemas']['QuotesOut']

/** O último fechamento que a API manda quando a fonte falha não conta: a tela já o tem. */
export function fromQuotes({ quotes }: Pick<Quotes, 'quotes'>): LivePrices {
  return Object.fromEntries(quotes.flatMap(quote => (quote.kind === 'delayed' && quote.traded_at
    ? [[quote.symbol, { price: quote.price, changePct: quote.change_pct ?? null, previousClose: quote.previous_close ?? null, day: quote.trade_date, at: quote.traded_at }]]
    : [])))
}

/** Mensagem `24hrMiniTicker` da Binance: `c` último preço, `o` preço de 24 h atrás, `E` hora. */
export function fromBinance(text: string): LivePrice | null {
  try {
    const { c, o, E } = JSON.parse(text) as { c?: string, o?: string, E?: number }
    const [price, open] = [Number(c), Number(o)]
    if (!(price > 0) || !(open > 0) || !E) return null
    const at = new Date(E).toISOString()
    return { price, changePct: (price / open - 1) * 100, previousClose: null, day: at.slice(0, 10), at }
  } catch {
    return null
  }
}

const cents = (value: number) => Math.round(value * 100) / 100

/** Só troca o preço da API por um de pregão mais novo ou, quando ele já é do momento, por um negócio posterior. */
function isNewer(position: Pick<Position, 'price_date' | 'price_at'>, live: LivePrice | undefined): live is LivePrice {
  if (!live) return false
  if (position.price_at) return Date.parse(live.at) >= Date.parse(position.price_at)
  return live.day > (position.price_date ?? '')
}

export function applyToPosition(position: Position, live: LivePrice | undefined): Position {
  if (!isNewer(position, live)) return position
  const value = cents(position.quantity * live.price)
  const result = position.invested == null ? null : cents(value - position.invested)
  return {
    ...position,
    price: live.price,
    price_date: live.day,
    price_at: live.at,
    value,
    result,
    result_pct: result === null || !position.invested ? null : result / position.invested * 100,
    day_change_pct: live.changePct,
    day_contribution: live.previousClose === null ? null : cents(position.quantity * (live.price - live.previousClose)),
  }
}

/**
 * Refaz os valores da carteira com os preços do pregão em andamento. O rendimento do ano não
 * muda: ele é contado por fechamento.
 */
export function applyPrices(summary: Summary, live: LivePrices): Summary {
  const updated = summary.positions.map(position => applyToPosition(position, live[position.symbol]))
  if (updated.every((position, i) => position === summary.positions[i])) return summary

  const day = updated.reduce((last, { price_at, price_date }) => (price_at && price_date && price_date > last ? price_date : last), '')
  const positions = updated.map((position) => {
    if (position.price_date === day) return position
    // Com cotação e sem negócio neste pregão, o preço não mudou. Sem cotação, não se sabe.
    const still = live[position.symbol] ? 0 : null
    return { ...position, day_change_pct: still, day_contribution: still }
  })
  const total = cents(positions.reduce((sum, { value }) => sum + (value ?? 0), 0))
  // Compra ou venda do dia muda a conta, e só o fechamento a acerta.
  const tradedSince = (summary.last_transaction_date ?? '') >= day
  const known = !tradedSince && positions.every(({ value, day_contribution }) => value == null || day_contribution != null)
  const change = known ? cents(positions.reduce((sum, position) => sum + (position.day_contribution ?? 0), 0)) : null
  const before = total - (change ?? 0)
  return {
    ...summary,
    positions: positions.map(position => ({ ...position, weight_pct: position.value == null || !total ? null : position.value / total * 100 })),
    total,
    day_change: change,
    day_change_pct: change === null || before <= 0 ? null : change / before * 100,
    session_date: day,
    unpriced_count: positions.filter(({ value }) => value == null).length,
  }
}

/** Hora do negócio mais recente entre as posições, quando os preços não são de fechamento. */
export function latestTrade(summary: Summary): string | null {
  const times = summary.positions.flatMap(({ price_at }) => price_at ?? []).sort((a, b) => Date.parse(a) - Date.parse(b))
  const last = times.at(-1) ?? null
  // Um só ativo sem fechamento não faz os outros serem de agora.
  return last && (!summary.session_date || summary.session_date === dayOf(last)) ? last : null
}

/** "de hoje", "de ontem, 29/12", "de 23/12". */
function ofDay(at: string, now: Date): string {
  const relative = relativeDay(at, now)
  if (relative === 'hoje') return 'de hoje'
  return `de ${relative ? `${relative}, ` : ''}${formatDay(at, now)}`
}

export interface PriceNote { at: string, delayMinutes: number, marketOpen: boolean }

/** De quando é o preço de um ativo, com o atraso da fonte enquanto o pregão anda. */
export function priceNote({ at, delayMinutes, marketOpen }: PriceNote, now = new Date()): string {
  const day = relativeDay(at, now) === 'hoje' ? '' : ` ${ofDay(at, now)}`
  return `Último negócio${day} às ${formatTime(at)}${marketOpen ? `, com atraso de cerca de ${delayMinutes} min` : ''}.`
}

/** O mesmo para a carteira, que junta horas diferentes: vale a do negócio mais recente. */
export function pricesNote({ at, delayMinutes, marketOpen }: PriceNote, now = new Date()): string {
  return `Preços ${ofDay(at, now)}, até ${formatTime(at)}${marketOpen ? `, com atraso de cerca de ${delayMinutes} min` : ''}.`
}

export function cryptoNote(at: string): string {
  return `Preço das ${formatTime(at)}, direto da Binance.`
}

/** Por que o rendimento não aparece, em vez de um número que não conta a carteira toda. */
export function awaitingPricesText(symbols: readonly string[]): string {
  const shown = symbols.length > 3 ? `${symbols.slice(0, 3).join(', ')} e mais ${symbols.length - 3}` : symbols.join(', ')
  return `O rendimento aparece quando chegarem os fechamentos de ${shown}, na manhã depois do próximo pregão. Sem eles, a conta sairia errada.`
}
