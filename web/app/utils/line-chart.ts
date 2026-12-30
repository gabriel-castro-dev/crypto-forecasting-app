import type { PerformancePoint } from '~/types/portfolio'
import type { ChartColorName } from './chart-colors'
import { formatPercent } from './format'

/** Medidas do gráfico de desempenho. Tudo puro: o componente só desenha o que sai daqui. */
const MONTHS = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

export interface SeriesStyle {
  key: 'portfolio_pct' | 'cdi_pct' | 'ibov_pct'
  label: string
  color: ChartColorName
  width: number
  dash: string
}

/** A cor e o traço acompanham a série (Design.md, seção 7). */
export const PERFORMANCE_SERIES: readonly SeriesStyle[] = [
  { key: 'portfolio_pct', label: 'Sua carteira', color: 'c1', width: 3, dash: '' },
  { key: 'cdi_pct', label: 'CDI', color: 'c2', width: 2, dash: '7 4' },
  { key: 'ibov_pct', label: 'Ibovespa', color: 'c3', width: 2, dash: '2 4' },
]

/** Valores redondos entre `low` e `high`. */
export function niceTicks(low: number, high: number, count: number): number[] {
  const raw = (high - low) / count
  const magnitude = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 5, 10].map(n => n * magnitude).find(n => n >= raw) ?? raw
  const ticks: number[] = []
  for (let i = Math.ceil(low / step); i * step <= high + step / 1e6; i++) ticks.push(Number((i * step).toFixed(6)))
  return ticks
}

/** Afasta textos que ficariam um em cima do outro, sem mudar a ordem nem sair da área. */
export function spreadLabels(positions: readonly number[], gap: number, max: number): number[] {
  const order = positions.map((_, i) => i).sort((a, b) => positions[a]! - positions[b]!)
  const placed = [...positions]
  order.forEach((index, i) => {
    if (i) placed[index] = Math.max(placed[index]!, placed[order[i - 1]!]! + gap)
  })
  for (let i = order.length - 1; i >= 0; i--) {
    const limit = i === order.length - 1 ? max : placed[order[i + 1]!]! - gap
    placed[order[i]!] = Math.min(placed[order[i]!]!, limit)
  }
  return placed
}

/** Meses no eixo, no meio de cada um; em período longo, anos. Pula os que não cabem. */
export function dateLabels(dates: readonly string[], xOf: (index: number) => number, minGap = 40): { x: number, text: string }[] {
  const months = new Set(dates.map(date => date.slice(0, 7))).size
  const size = months > 14 ? 4 : 7
  const groups: { key: string, first: number, last: number }[] = []
  dates.forEach((date, i) => {
    const key = date.slice(0, size)
    const current = groups.at(-1)
    if (current?.key === key) current.last = i
    else groups.push({ key, first: i, last: i })
  })
  const labels = groups.map(({ key, first, last }) => ({
    x: (xOf(first) + xOf(last)) / 2,
    text: size === 4 ? key : MONTHS[Number(key.slice(5)) - 1] ?? '',
  }))
  const shown: typeof labels = []
  for (const label of labels) {
    if (!shown.length || label.x - shown.at(-1)!.x >= minGap) shown.push(label)
  }
  return shown
}

export function performanceChart(points: readonly PerformancePoint[], width: number, height: number) {
  const compact = width < 500
  const area = { left: 44, right: width - (compact ? 72 : 112), top: 12, bottom: height - 28 }
  const series = PERFORMANCE_SERIES.filter(style => points.some(point => point[style.key] != null))
  const values = points.flatMap(point => series.map(style => point[style.key])).filter(value => value != null)
  const [rawLow, rawHigh] = [Math.min(0, ...values), Math.max(0, ...values)]
  const pad = Math.max((rawHigh - rawLow) * 0.06, 0.5)
  const [low, high] = [rawLow - pad, rawHigh + pad]

  const x = (index: number) => area.left + (area.right - area.left) * (points.length > 1 ? index / (points.length - 1) : 1)
  const y = (value: number) => area.bottom - (area.bottom - area.top) * (value - low) / (high - low)

  const lines = series.map((style) => {
    let path = ''
    let last = 0
    points.forEach((point, i) => {
      const value = point[style.key]
      if (value == null) return
      path += `${path ? 'L' : 'M'}${x(i).toFixed(1)} ${y(value).toFixed(1)}`
      last = i
    })
    const value = points[last]?.[style.key] ?? 0
    return { ...style, path, end: { x: x(last), y: y(value), value } }
  })
  const labelY = spreadLabels(lines.map(line => line.end.y), 34, area.bottom - 8)

  return {
    area,
    x,
    y,
    indexAt: (px: number) => Math.max(0, Math.min(points.length - 1, Math.round((px - area.left) / (area.right - area.left) * (points.length - 1)))),
    ticks: niceTicks(low, high, 5).map(value => ({ value, y: y(value), text: formatPercent(value, Number.isInteger(value) ? 0 : 1) })),
    dates: dateLabels(points.map(point => point.date), x),
    lines: lines.map((line, i) => ({ ...line, label: compact && line.key === 'portfolio_pct' ? 'Carteira' : line.label, labelY: labelY[i]! })),
  }
}

/** Linhas da tabela: todas as sessões, ou o fim de cada mês quando o período é longo. */
export function tableRows(points: readonly PerformancePoint[], limit = 260): PerformancePoint[] {
  const rows = points.length <= limit
    ? [...points]
    : points.filter((point, i) => points[i + 1]?.date.slice(0, 7) !== point.date.slice(0, 7))
  return rows.reverse()
}

export function monthColumns(amounts: readonly number[], width: number, height: number) {
  const area = { left: 44, right: width, top: 22, bottom: height - 26 }
  const high = Math.max(...amounts, 1)
  const slot = (area.right - area.left) / amounts.length
  const bar = Math.min(24, slot * 0.6)
  const y = (value: number) => area.bottom - (area.bottom - area.top) * value / high
  return {
    area,
    indexAt: (px: number) => Math.max(0, Math.min(amounts.length - 1, Math.floor((px - area.left) / slot))),
    ticks: niceTicks(0, high, 3).map(value => ({ value, y: y(value) })),
    columns: amounts.map((value, i) => ({
      value,
      month: MONTHS[i] ?? '',
      center: area.left + slot * (i + 0.5),
      top: y(value),
      left: area.left + slot * (i + 0.5) - bar / 2,
      width: bar,
      // Só os dois maiores levam número, para não virar tabela.
      labelled: value > 0 && [...amounts].sort((a, b) => b - a).indexOf(value) < 2,
    })),
  }
}
