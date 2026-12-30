import type { Projection, Wealth, WealthMonth } from '~/types/portfolio'
import { dayOf, formatDay, formatMoney } from './br-format'
import { formatNumber } from './format'
import { joinNames, monthPercent, roundPercent } from './home'
import { spreadLabels } from './line-chart'
import { MONTHS_SHORT } from './portfolio'

/** "Para onde pode ir" (Design.md, seção 5): medidas e textos. O componente só desenha. */

type Whole = NonNullable<Projection['whole']>
export interface WealthRange extends Whole {
  months: Projection['horizon_months']
  date: string
}

/** Faixas que valem para a carteira toda, da mais próxima à mais distante. */
export function wealthRanges(projections: readonly Projection[]): WealthRange[] {
  return projections
    .flatMap(({ whole, represents_portfolio: represents, horizon_months: months, target_date: date }) => (whole && represents ? [{ ...whole, months, date }] : []))
    .sort((a, b) => a.months - b.months)
}

export function pastMonths(wealth: Pick<Wealth, 'months'>, limit: number): WealthMonth[] {
  return wealth.months.slice(-limit).filter((month): month is WealthMonth => month.exists)
}

/** `05/04`: o fim da faixa está sempre perto, então o ano só atrapalha. */
const shortDay = (date: string) => `${date.slice(8)}/${date.slice(5, 7)}`

// ---------- Números curtos ----------

const trimmed = (value: number, decimals: number) => formatNumber(value, decimals).replace(/,(\d*?)0+$/, (_, kept: string) => (kept ? `,${kept}` : ''))

/** `90 mil`, `12,5 mil`, `1,2 mi`, `500`. */
export function axisText(value: number, step: number): string {
  if (value === 0) return '0'
  if (step >= 100_000) return `${trimmed(value / 1_000_000, 2)} mi`
  if (Math.abs(value) >= 1000 && step >= 100) return `${trimmed(value / 1000, 2)} mil`
  return trimmed(value, step % 1 ? 2 : 0)
}

/**
 * Escreve um grupo de valores do mesmo jeito: "R$ 92,4 mil" em carteira grande, "R$ 13.869" em
 * carteira pequena ou quando o arredondamento deixaria dois deles iguais.
 */
export function moneyWriter(values: readonly number[]): (value: number) => string {
  const biggest = Math.max(...values.map(Math.abs), 0)
  const full = (value: number) => formatMoney(value, { decimals: biggest < 1000 ? 2 : 0 })
  if (biggest < 20_000) return full
  const [divisor, decimals, unit] = biggest >= 1_000_000 ? [1_000_000, 2, 'mi'] as const : [1000, 1, 'mil'] as const
  const short = (value: number) => `${formatMoney(value / divisor, { decimals })} ${unit}`
  const different = new Set(values).size
  return new Set(values.map(short)).size === different ? short : full
}

// ---------- Escala ----------

/** Eixo de números redondos: começa no primeiro abaixo do menor ponto, não em zero. */
export function valueScale(values: readonly number[]): { low: number, high: number, ticks: number[], step: number } {
  const [min, max] = [Math.min(...values), Math.max(...values)]
  // Carteira parada: sem um tamanho mínimo, centavos virariam uma montanha.
  const span = Math.max(max - min, Math.abs(max) * 0.05, 1)
  const raw = span / 4
  const magnitude = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 2.5, 5, 10].map(n => n * magnitude).find(n => n >= raw) ?? raw
  const start = Math.floor(min / step)
  const high = Math.max(max, min + span)
  const ticks: number[] = []
  for (let i = start; i * step <= high; i++) ticks.push(Number((i * step).toFixed(6)))
  return { low: ticks[0]!, high, ticks, step }
}

// ---------- Desenho ----------

export interface ChartPoint {
  x: number
  y: number
  month: WealthMonth | null
  range: WealthRange | null
}

const SUN = 20
const LABEL_GAP = 44
const line = (points: readonly (readonly [number, number])[]) => points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('')

export function wealthChart(input: { months: readonly WealthMonth[], ranges: readonly WealthRange[], width: number, height: number, now?: Date }) {
  const { months, ranges, width, height, now = new Date() } = input
  const today = months.at(-1)
  if (!today) return null
  const sideLabels = ranges.length > 0 && width >= 560
  const values = [...months.flatMap(month => [month.value, month.contributions_total]), ...ranges.flatMap(range => [range.lower, range.upper])]
  const scale = valueScale(values)

  const ticks = scale.ticks.map(value => ({ value, text: axisText(value, scale.step) }))
  // O espaço do eixo acompanha o maior número escrito nele.
  const axis = Math.max(62, 14 + 7.6 * Math.max(...ticks.map(tick => tick.text.length)))

  const longest = Math.max(...endLabels(ranges).map(end => `${end.name}, ${end.pct}`.length), 0)
  const area = { left: axis, right: width - (sideLabels ? Math.max(150, 8 + 7.2 * longest) : 4), top: SUN + 6, bottom: height - 36 }
  const [first, last] = [area.left + 14, area.right - (ranges.length ? 21 : SUN + 6)]
  const ahead = ranges.at(-1)?.months ?? 0
  const now0 = months.length - 1
  const slots = Math.max(now0 + ahead, 1)
  const slot = (last - first) / slots
  const x = (position: number) => first + slot * position
  const y = (value: number) => area.bottom - (area.bottom - area.top) * (value - scale.low) / (scale.high - scale.low)

  const past: ChartPoint[] = months.map((month, i) => ({ x: x(i), y: y(month.value), month, range: null }))
  const sun = past.at(-1)!
  const future: ChartPoint[] = ranges.map(range => ({ x: x(now0 + range.months), y: y(range.middle), month: null, range }))

  const invested = months.map((month, i) => [x(i), y(month.contributions_total)] as const)
  const own = past.map(point => [point.x, point.y] as const)

  const dates = axisDates({ months, ranges, x, slot, now })
  const labelY = spreadLabels(['upper', 'middle', 'lower'].map((key) => {
    const end = ranges.at(-1)
    return end ? Math.max(y(end[key as 'upper']), SUN) : 0
  }), LABEL_GAP, area.bottom - 14)

  return {
    area,
    sun,
    points: [...past, ...future],
    dots: past.slice(0, -1),
    ticks: ticks.map(tick => ({ ...tick, y: y(tick.value) })),
    dates,
    ownLine: months.length > 1 ? line(own) : '',
    investedLine: months.length > 1 ? line(invested) : '',
    earnedArea: months.length > 1 ? `${line(own)}${line([...invested].reverse()).replace('M', 'L')}Z` : '',
    range: ranges.length ? rangePaths(today.value, ranges, position => x(now0 + position), y) : null,
    endLabels: sideLabels ? { x: last + 16, upper: labelY[0]!, middle: labelY[1]!, lower: labelY[2]! } : null,
    indexAt: (px: number) => {
      const all = [...past, ...future]
      return all.reduce((best, point, i) => (Math.abs(point.x - px) < Math.abs(all[best]!.x - px) ? i : best), 0)
    },
  }
}

/**
 * A faixa abre com a raiz do tempo, como a oscilação de preço, e passa exatamente pelos pontos que a
 * API mandou. Entre eles é só o traço: a leitura mostra apenas os pontos.
 */
function rangePaths(start: number, ranges: readonly WealthRange[], x: (months: number) => number, y: (value: number) => number) {
  const known = [{ months: 0, middle: start, up: 0, down: 0 }, ...ranges.map(range => ({
    months: range.months, middle: range.middle, up: range.upper - range.middle, down: range.middle - range.lower,
  }))]
  const upper: [number, number][] = []
  const lower: [number, number][] = []
  const STEPS = 16
  known.slice(1).forEach((to, i) => {
    const from = known[i]!
    for (let step = i ? 1 : 0; step <= STEPS; step++) {
      // Passos menores perto do começo, onde a curva é mais fechada.
      const months = from.months + (to.months - from.months) * (step / STEPS) ** 2
      const time = (months - from.months) / (to.months - from.months)
      const width = (Math.sqrt(months) - Math.sqrt(from.months)) / (Math.sqrt(to.months) - Math.sqrt(from.months))
      const middle = from.middle + (to.middle - from.middle) * time
      upper.push([x(months), y(middle + from.up + (to.up - from.up) * width)])
      lower.push([x(months), y(middle - from.down - (to.down - from.down) * width)])
    }
  })
  return {
    area: `${line(upper)}${line([...lower].reverse()).replace('M', 'L')}Z`,
    upper: line(upper),
    lower: line(lower),
    middle: line(known.map(point => [x(point.months), y(point.middle)] as const)),
  }
}

/** Datas do eixo que cabem: hoje e o fim da faixa primeiro, depois o resto, de hoje para trás. */
function axisDates(input: { months: readonly WealthMonth[], ranges: readonly WealthRange[], x: (position: number) => number, slot: number, now: Date }) {
  const { months, ranges, x, slot, now } = input
  const last = months.length - 1
  const until = months[last]!.until
  const labels = [{ x: x(last), text: until === dayOf(now) ? 'hoje' : formatDay(until, now), isToday: true }]
  for (const range of [...ranges].reverse()) {
    const at = x(last + range.months)
    if (labels.every(label => Math.abs(label.x - at) >= 41)) labels.push({ x: at, text: shortDay(range.date), isToday: false })
  }
  const every = Math.max(1, Math.ceil(38 / slot))
  for (let i = last - every; i >= 0; i -= every) {
    labels.push({ x: x(i), text: MONTHS_SHORT[Number(months[i]!.month.slice(5)) - 1] ?? '', isToday: false })
  }
  return labels.sort((a, b) => a.x - b.x)
}

// ---------- Textos ----------

export interface EndLabel { key: 'lower' | 'middle' | 'upper', name: string, pct: string, money: string }

const signOf = (pct: number) => Math.sign(Number(pct.toFixed(1)))

/** O pior caso provável ainda é ganho: comum em carteira quase toda de renda fixa. */
const neverFalls = (range: WealthRange) => signOf(range.lower_pct) >= 0

/**
 * "Se cair" e "Se subir" só quando os números de fato caem e sobem, em todos os prazos. Senão, nomes
 * que não prometem direção.
 */
export function rangeNames(ranges: readonly WealthRange[]): Record<EndLabel['key'], string> {
  const bothWays = ranges.every(range => !neverFalls(range) && signOf(range.upper_pct) > 0)
  return bothWays
    ? { lower: 'Se cair', middle: 'No meio', upper: 'Se subir' }
    : { lower: 'No pior caso provável', middle: 'No meio', upper: 'No melhor caso provável' }
}

/** Os três valores de um prazo: por padrão, o fim da faixa. */
export function endLabels(ranges: readonly WealthRange[], end = ranges.at(-1)): EndLabel[] {
  if (!end) return []
  const names = rangeNames(ranges)
  const write = moneyWriter([end.lower, end.middle, end.upper])
  return [
    { key: 'lower', name: names.lower, pct: roundPercent(end.lower_pct), money: write(end.lower) },
    { key: 'middle', name: names.middle, pct: signOf(end.middle_pct) ? roundPercent(end.middle_pct) : 'igual a hoje', money: write(end.middle) },
    { key: 'upper', name: names.upper, pct: roundPercent(end.upper_pct), money: write(end.upper) },
  ]
}

export function wealthChartTitle(ranges: readonly WealthRange[]): string {
  const months = ranges.at(-1)?.months
  return months ? `Para onde pode ir em ${months === 1 ? '1 mês' : `${months} meses`}` : 'Como sua carteira chegou até aqui'
}

/** `R$ 84,2 mil a R$ 89,3 mil`; com valores ocultos, `−2,5% a +3,4%`. */
function between(range: WealthRange, hidden: boolean): string {
  const write = moneyWriter([range.lower, range.upper])
  return hidden ? `${roundPercent(range.lower_pct)} a ${roundPercent(range.upper_pct)}` : `${write(range.lower)} a ${write(range.upper)}`
}

/** O que ficou parado na conta: "os fundos não têm projeção e entram com o valor de hoje". */
function stillText(leftOut: Projection['left_out'], wealth: Pick<Wealth, 'classes'>): string {
  if (!leftOut.length) return ''
  const funds = leftOut.filter(item => item.asset_class === 'fund')
  const allFunds = funds.length > 0 && funds.length === wealth.classes.find(row => row.asset_class === 'fund')?.items_count
  const others = leftOut.filter(item => !allFunds || item.asset_class !== 'fund').map(item => (item.asset_class === 'fixed_income' || item.asset_class === 'fund' ? item.name : item.key))
  const names = joinNames([...(allFunds ? ['os fundos'] : []), ...others])
  const many = allFunds || others.length > 1
  return `; ${names} não ${many ? 'têm' : 'tem'} projeção e ${many ? 'entram' : 'entra'} com o valor de hoje`
}

/**
 * O acerto medido em 3 meses, papel por papel, e não os 80% que o modelo busca: 75% de 2019 a 2025 e
 * 73% no último ano (docs/ml/experiments.md, B3-2). Ao medir de novo, mude aqui e em `hitChance`.
 */
const MEASURED = 'nos testes com o passado, os preços ficaram dentro da faixa em cerca de 3 de cada 4 vezes'

/** O texto que acompanha a faixa, sempre inteiro; sem faixa, o motivo. */
export function projectionNote(wealth: Pick<Wealth, 'projections' | 'classes'>, hidden: boolean): string {
  const ranges = wealthRanges(wealth.projections)
  const end = ranges.at(-1)
  if (!end) {
    const partial = wealth.projections.find(projection => !projection.represents_portfolio)
    const reason = partial
      ? `só ${formatNumber(partial.covered_pct, 0)}% da carteira tem histórico suficiente`
      : 'nenhum papel da carteira tem histórico suficiente'
    return `Ainda não dá para estimar os próximos meses: ${reason}. A faixa aparece aqui quando tiver.`
  }
  const source = wealth.projections.find(projection => projection.horizon_months === end.months)!
  const covered = Math.round(source.covered_pct)
  const near = ranges.length > 1 ? ranges[0] : null
  return [
    `A área amarela é uma estimativa, não promessa: ${MEASURED}.`,
    ranges.some(neverFalls) ? 'O pior caso provável não é o pior possível: o valor pode sair da área e cair.' : '',
    near ? `Em ${near.months} mês, até ${shortDay(near.date)}, de ${between(near, hidden)}.` : '',
    source.left_out.length ? `Cobre ${Math.min(covered, 99)}% da carteira${stillText(source.left_out, wealth)}.` : 'Cobre toda a carteira.',
    source.uses_historical_ranges ? 'Calculada da oscilação passada.' : '',
    'Não conta depósitos novos.',
  ].filter(Boolean).join(' ')
}

/** Data de cada ponto: "novembro" vira "nov" com o fim do mês; o último é hoje. */
export function pointTitle(point: Pick<ChartPoint, 'month' | 'range'>, now = new Date()): string {
  if (point.range) return `Em ${point.range.months === 1 ? '1 mês' : `${point.range.months} meses`}, ${shortDay(point.range.date)}`
  const until = point.month!.until
  return until === dayOf(now) ? 'Hoje' : formatDay(until, now)
}

/** As linhas do balão, iguais no leitor de tela. Com valores ocultos, só porcentagem. */
export function pointRows(point: Pick<ChartPoint, 'month' | 'range'>, hidden: boolean, ranges: readonly WealthRange[] = point.range ? [point.range] : []): { key: string, name: string, text: string }[] {
  if (point.range) {
    return endLabels(ranges, point.range).reverse().map(({ key, name, pct, money }) => ({ key, name, text: hidden ? pct : `${money} (${pct})` }))
  }
  const month = point.month!
  const pct = monthPercent(month)
  if (hidden) return [{ key: 'earned', name: 'Rendeu no mês', text: pct === null ? 'sem dado' : roundPercent(pct) }]
  const money = (value: number) => formatMoney(value, { decimals: 2 })
  return [{ key: 'own', name: 'O que você tem', text: money(month.value) }, { key: 'invested', name: 'O que você colocou', text: money(month.contributions_total) }]
}

/** Nome do gráfico para o leitor de tela. */
export function chartLabel(months: readonly WealthMonth[], ranges: readonly WealthRange[], hidden: boolean): string {
  const [first, today, end] = [months[0], months.at(-1), ranges.at(-1)]
  if (!first || !today) return ''
  const value = hidden ? '' : `, ${formatMoney(today.value, { decimals: 0 })}`
  const past = months.length > 1 ? `Valor da carteira de ${MONTHS_SHORT[Number(first.month.slice(5)) - 1]} até hoje${value}` : `Valor da carteira hoje${value}`
  if (!end) return `${past}.`
  return `${past}, e faixa provável em ${end.months === 1 ? '1 mês' : `${end.months} meses`}, até ${shortDay(end.date)}: de ${between(end, hidden)}.`
}
