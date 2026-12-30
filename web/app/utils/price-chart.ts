import type { DailyBar, IndicatorPoint } from '~/types/api'
import { NO_DATA } from './br-format'
import { formatNumber, priceDecimals } from './format'

export type Period = '1m' | '6m' | '1a' | '5a'

export const PERIODS: readonly { value: Period, label: string }[] = [
  { value: '1m', label: '1 mês' },
  { value: '6m', label: '6 meses' },
  { value: '1a', label: '1 ano' },
  { value: '5a', label: '5 anos' },
]

const MONTHS: Record<Period, number> = { '1m': 1, '6m': 6, '1a': 12, '5a': 60 }
const PERIOD_TEXT: Record<Period, string> = { '1m': '1 mês', '6m': '6 meses', '1a': '12 meses', '5a': '5 anos' }

export type CandleStep = 'day' | 'week' | 'month'

export function chartTitle(period: Period, currency: 'BRL' | 'USD'): string {
  return `${currency === 'USD' ? 'Preço em dólar' : 'Preço'} em ${PERIOD_TEXT[period]}`
}

/** Primeiro dia do período, `AAAA-MM-DD`. */
export function periodStart(period: Period, now = new Date()): string {
  const start = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() - MONTHS[period], 1))
  const lastDay = new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth() + 1, 0)).getUTCDate()
  start.setUTCDate(Math.min(now.getUTCDate(), lastDay))
  return start.toISOString().slice(0, 10)
}

/** Quanto tempo cabe em cada ponto, para caber também na tela do celular. */
export function candleStep(period: Period, advanced: boolean): CandleStep {
  if (period === '5a') return advanced ? 'month' : 'week'
  return advanced && period !== '1m' ? 'week' : 'day'
}

export interface Candle {
  /** Última sessão do grupo. */
  date: string
  open: number
  high: number
  low: number
  close: number
}

function groupOf(date: string, step: CandleStep): string {
  if (step === 'day') return date
  if (step === 'month') return date.slice(0, 7)
  const day = new Date(date)
  day.setUTCDate(day.getUTCDate() - ((day.getUTCDay() + 6) % 7))
  return day.toISOString().slice(0, 10)
}

/** Barras da API (mais nova primeiro) → velas do dia, da semana ou do mês, da mais antiga para a mais nova. */
export function toCandles(bars: readonly DailyBar[], step: CandleStep): Candle[] {
  const candles: Candle[] = []
  let group = ''
  for (const bar of [...bars].sort((a, b) => a.trade_date.localeCompare(b.trade_date))) {
    const current = groupOf(bar.trade_date, step)
    const last = candles.at(-1)
    if (last && current === group) {
      last.date = bar.trade_date
      last.high = Math.max(last.high, bar.high)
      last.low = Math.min(last.low, bar.low)
      last.close = bar.close
    } else {
      candles.push({ date: bar.trade_date, open: bar.open, high: bar.high, low: bar.low, close: bar.close })
      group = current
    }
  }
  return candles
}

export type LineKey = 'sma_20' | 'sma_50' | 'sma_200' | 'rsi_14'

/** Valor do indicador em cada vela; `null` onde ainda não há histórico. */
export function alignIndicator(candles: readonly Candle[], history: readonly IndicatorPoint[], key: LineKey): (number | null)[] {
  const byDate = new Map(history.map(point => [point.trade_date, point[key] ?? null]))
  return candles.map(candle => byDate.get(candle.date) ?? null)
}

/** Pontos vazios depois do último fechamento: a faixa ocupa sempre a mesma fração do gráfico. */
export function futureSlots(count: number): number {
  return Math.max(4, Math.round(count * 0.36))
}

/**
 * Contorno da faixa saindo do último fechamento. Abre com a raiz do tempo, como a incerteza;
 * só a ponta é a previsão, por isso o texto fala do preço no fim do prazo.
 */
export function rangeOutline(last: number, lower: number, upper: number, slots: number): { lower: number, upper: number }[] {
  return Array.from({ length: slots + 1 }, (_, i) => {
    const opening = Math.sqrt(i / slots)
    return { lower: last + (lower - last) * opening, upper: last + (upper - last) * opening }
  })
}

/** Preço ou média sem moeda, para eixo e tabela. Abaixo de 1, com as casas que o preço pede. */
export function priceNumber(value: number | null | undefined, opts: { short?: boolean } = {}): string {
  if (value == null) return NO_DATA
  const abs = Math.abs(value)
  if (abs > 0 && abs < 1) return formatNumber(value, priceDecimals(abs))
  return formatNumber(value, opts.short && abs >= 1000 ? 0 : 2)
}
