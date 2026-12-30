import type { Period } from '~/types/portfolio'
import { dayOf, formatDay } from './br-format'
import { formatNumber } from './format'

interface Returns {
  portfolio: number
  cdi: number
  ibov?: number | null
}

const round = (value: number) => Math.round(value * 10) / 10 || 0

/**
 * Conclusão da comparação, sem o sujeito: "rendeu mais que o Ibovespa e menos que o CDI".
 * Carteira em queda não "rende mais": "caiu 2,1%, resultado melhor que o do Ibovespa".
 */
export function comparisonSentence({ portfolio, cdi, ibov }: Returns): string {
  const mine = round(portfolio)
  const others = [{ name: 'Ibovespa', value: ibov }, { name: 'CDI', value: cdi }]
    .flatMap(({ name, value }) => (value == null ? [] : [{ name, diff: mine - round(value) }]))
  const fell = mine < 0
  const names = (test: (diff: number) => boolean, article: string) =>
    others.filter(other => test(other.diff)).map(other => `${article} ${other.name}`).join(' e ')

  const [article, equalArticle] = fell ? ['o do', 'ao do'] : ['o', 'ao']
  const groups: [string, string][] = [
    [fell ? 'melhor que' : 'mais que', names(diff => diff > 0, article)],
    ['igual', names(diff => diff === 0, equalArticle)],
    [fell ? 'pior que' : 'menos que', names(diff => diff < 0, article)],
  ]
  const text = groups.filter(([, list]) => list).map(([word, list]) => `${word} ${list}`).join(' e ')
  return fell ? `caiu ${formatNumber(-mine, 1)}%, resultado ${text}` : `rendeu ${text}`
}

const PERIOD_MONTHS = { '6m': 6, '12m': 12 } as const
const TOLERANCE_MS = 10 * 86_400_000

/** "Em 2026", "Nos últimos 6 meses" ou, se a carteira é mais nova que o período, "Desde 02/12". */
export function periodTitle(period: Period, startDate: string, now = new Date()): string {
  const since = `Desde ${formatDay(startDate, now)}`
  if (period === 'all') return since
  if (period === 'ytd') return startDate.endsWith('-01-01') ? `Em ${startDate.slice(0, 4)}` : since
  const expected = new Date(dayOf(now))
  expected.setUTCMonth(expected.getUTCMonth() - PERIOD_MONTHS[period])
  return Date.parse(startDate) - expected.getTime() > TOLERANCE_MS ? since : `Nos últimos ${PERIOD_MONTHS[period]} meses`
}

/** Barras de comparação: com valor negativo, a linha do zero sai da esquerda. Posições em %. */
export function compareBars(values: readonly number[]): { zero: number, bars: { left: number, width: number }[] } {
  const low = Math.min(0, ...values)
  const span = (Math.max(0, ...values) - low) || 1
  const at = (value: number) => (value - low) / span * 100
  return { zero: at(0), bars: values.map(value => ({ left: Math.min(at(0), at(value)), width: Math.abs(value) / span * 100 })) }
}
