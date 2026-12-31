<script setup lang="ts">
import {
  CandlestickSeries, ColorType, LineSeries, LineStyle, TickMarkType, createChart,
  type IChartApi, type ISeriesApi, type LineWidth, type SeriesType, type Time, type UTCTimestamp,
} from 'lightweight-charts'
import type { ChartLine } from '~/composables/useChartLines'
import type { Candle, CandleStep } from '~/utils/price-chart'
import { formatDay, formatMoney, type Currency } from '~/utils/br-format'
import { formatNumber } from '~/utils/format'
import { futureSlots, priceNumber, rangeOutline } from '~/utils/price-chart'
import { RangePrimitive } from '~/utils/range-primitive'
import { rootScale } from '~/utils/scale'

/**
 * Preço com a faixa saindo do último fechamento. O período é fixo: nada de arrastar ou aproximar, para
 * a rolagem da página passar direto. Ponteiro, dedo e setas mostram os valores no mesmo balão.
 */
const props = defineProps<{
  label: string
  candles: readonly Candle[]
  step: CandleStep
  currency: Currency
  /** `text` é até quando ela vale, no eixo. */
  range?: { lower: number, upper: number, title: string, text: string } | null
  advanced?: boolean
  hollowUp?: boolean
  /** Linhas do modo avançado, alinhadas com `candles`. */
  lines?: readonly (ChartLine & { values: readonly (number | null)[] })[]
}>()

const MONTHS = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
const DAY = 86_400

const container = useTemplateRef('container')
const colors = useChartColors()

const seconds = (date: string) => (Date.parse(date) / 1000) as UTCTimestamp
const last = computed(() => props.candles.at(-1) ?? null)
const lastTime = computed(() => (last.value ? seconds(last.value.date) : 0))
const slots = computed(() => (props.range ? futureSlots(props.candles.length) : 0))
const futureTime = (i: number) => (lastTime.value + i * DAY) as UTCTimestamp

const rsi = computed(() => (props.advanced ? props.lines?.find(line => line.key === 'rsi_14') : undefined))
const averages = computed(() => (props.advanced ? props.lines?.filter(line => line.key !== 'rsi_14') ?? [] : []))

let chart: IChartApi | null = null
let main: ISeriesApi<SeriesType> | null = null
let drawn: ISeriesApi<SeriesType>[] = []
let primitive: RangePrimitive | null = null

const axisNumber = (value: number) => priceNumber(value, { short: true })
/** `40`, não `40,00`: no eixo, os números já são redondos. */
const tickNumber = (value: number) => axisNumber(value).replace(/,00$/, '')

function tickLabel(time: Time, type: TickMarkType): string {
  if (typeof time !== 'number' || time > lastTime.value) return ''
  const date = new Date(time * 1000)
  if (type === TickMarkType.Year) return String(date.getUTCFullYear())
  if (type === TickMarkType.Month) return MONTHS[date.getUTCMonth()]!
  return `${String(date.getUTCDate()).padStart(2, '0')}/${String(date.getUTCMonth() + 1).padStart(2, '0')}`
}

function chartOptions() {
  const c = colors.value
  return {
    layout: {
      background: { type: ColorType.Solid, color: 'transparent' },
      textColor: c.axis,
      fontFamily: 'Gabarito, system-ui, sans-serif',
      fontSize: 15 * rootScale(),
      // O crédito exigido pela licença está em texto, embaixo do gráfico.
      attributionLogo: false,
      panes: { separatorColor: c.border, separatorHoverColor: c.border, enableResize: false },
    },
    grid: { vertLines: { visible: false }, horzLines: { color: c.grid } },
    crosshair: {
      vertLine: { color: c.axis, width: 1 as const, style: LineStyle.Solid, labelVisible: false },
      horzLine: { visible: false, labelVisible: false },
    },
    rightPriceScale: { visible: false },
    leftPriceScale: { visible: true, borderVisible: false, entireTextOnly: true, scaleMargins: { top: 0.12, bottom: 0.12 } },
    timeScale: { borderVisible: false, minBarSpacing: 0.05, tickMarkFormatter: tickLabel, fixLeftEdge: true },
    localization: { locale: 'pt-BR' },
    handleScroll: false,
    handleScale: false,
  }
}

const priceFormat = { type: 'custom' as const, formatter: tickNumber, minMove: 0.00000001 }
const quiet = { priceLineVisible: false, lastValueVisible: false, priceScaleId: 'left' }

/** A escala de preço inclui a faixa inteira. */
function withRange(original: () => { priceRange: { minValue: number, maxValue: number } | null } | null) {
  const found = original()
  if (!props.range || !found?.priceRange) return found
  return {
    ...found,
    priceRange: {
      minValue: Math.min(found.priceRange.minValue, props.range.lower),
      maxValue: Math.max(found.priceRange.maxValue, props.range.upper),
    },
  }
}

const candleColors = () => ({
  upColor: props.hollowUp ? colors.value.surface : colors.value.up,
  downColor: colors.value.down,
  borderUpColor: colors.value.up,
  borderDownColor: colors.value.down,
  wickUpColor: colors.value.up,
  wickDownColor: colors.value.down,
})

const DASH = { solid: LineStyle.Solid, dashed: LineStyle.Dashed, dotted: LineStyle.Dotted }

function draw() {
  if (!chart) return
  if (main && primitive) main.detachPrimitive(primitive)
  for (const series of drawn) chart.removeSeries(series)
  drawn = []
  while (chart.panes().length > 1) chart.removePane(chart.panes().length - 1)

  const future = Array.from({ length: slots.value }, (_, i) => ({ time: futureTime(i + 1) }))
  if (props.advanced) {
    const series = chart.addSeries(CandlestickSeries, { ...candleColors(), ...quiet, priceFormat, autoscaleInfoProvider: withRange })
    series.setData([...props.candles.map(({ date, ...prices }) => ({ time: seconds(date), ...prices })), ...future])
    main = series
  } else {
    const series = chart.addSeries(LineSeries, { color: colors.value.line, lineWidth: 2, ...quiet, priceFormat, autoscaleInfoProvider: withRange })
    series.setData([...props.candles.map(candle => ({ time: seconds(candle.date), value: candle.close })), ...future])
    main = series
  }
  drawn.push(main)

  const addLine = (line: NonNullable<typeof rsi.value>, pane: number, options: object) => {
    const series = chart!.addSeries(LineSeries, {
      color: colors.value[line.color], lineStyle: DASH[line.dash], lineWidth: 2 as LineWidth, crosshairMarkerVisible: false, ...quiet, ...options,
    }, pane)
    series.setData(props.candles.map((candle, i) => {
      const value = line.values[i]
      return value == null ? { time: seconds(candle.date) } : { time: seconds(candle.date), value }
    }))
    drawn.push(series)
    return series
  }
  for (const line of averages.value) addLine(line, 0, { priceFormat })
  if (rsi.value) {
    const series = addLine(rsi.value, 1, {
      lineWidth: 1,
      // Só 30 e 70 importam no eixo.
      priceFormat: { type: 'custom', formatter: (value: number) => ([30, 70].includes(value) ? String(value) : ''), minMove: 1 },
      autoscaleInfoProvider: () => ({ priceRange: { minValue: 10, maxValue: 90 } }),
    })
    for (const price of [30, 70]) {
      series.createPriceLine({
        price, color: colors.value.border, lineWidth: 1, lineStyle: LineStyle.Solid, title: '',
        axisLabelVisible: true, axisLabelColor: colors.value.surface, axisLabelTextColor: colors.value.axis,
      })
    }
    chart.panes()[0]?.setStretchFactor(0.76)
    chart.panes()[1]?.setStretchFactor(0.24)
  }

  primitive = new RangePrimitive()
  main.attachPrimitive(primitive)
  drawRange()
  chart.timeScale().setVisibleLogicalRange({ from: -0.5, to: props.candles.length + slots.value - 0.5 })
}

function drawRange() {
  const c = colors.value
  const { range } = props
  primitive?.set({
    outline: range && last.value
      ? rangeOutline(last.value.close, range.lower, range.upper, slots.value).map((point, i) => ({ time: futureTime(i), ...point }))
      : [],
    last: last.value ? { time: lastTime.value as UTCTimestamp, price: last.value.close } : null,
    labels: range ? { lower: axisNumber(range.lower), upper: axisNumber(range.upper) } : null,
    colors: { bandFrom: c.bandFrom, band: c.band, edge: c.bandEdge, sun: c.sun, halo: c.halo, surface: c.surface, text: c.text },
  })
}

function recolor() {
  if (!chart || !main) return
  chart.applyOptions(chartOptions())
  main.applyOptions(props.advanced ? candleColors() : { color: colors.value.line })
  // A ordem de `drawn` é a de `draw`: preço, médias e IFR.
  ;[...averages.value, ...(rsi.value ? [rsi.value] : [])].forEach((line, i) => drawn[i + 1]?.applyOptions({ color: colors.value[line.color] }))
  drawRange()
}

// ---------- Balão ----------
/** O eixo de preço fica à esquerda, e as coordenadas da biblioteca começam depois dele. */
const axisWidth = () => chart?.priceScale('left').width() ?? 0
/** Índice da vela; `candles.length` é a faixa. */
const active = ref<number | null>(null)
const activeX = ref(0)
const byKeyboard = ref(false)
const lastIndex = computed(() => props.candles.length - (props.range ? 0 : 1))

function show(index: number) {
  if (!chart || !main || !props.candles.length) return
  active.value = Math.min(Math.max(index, 0), lastIndex.value)
  const candle = props.candles[active.value]
  const time = candle ? seconds(candle.date) : futureTime(slots.value)
  activeX.value = axisWidth() + (chart.timeScale().timeToCoordinate(time) ?? 0)
  if (candle) chart.setCrosshairPosition(candle.close, time, main)
  else chart.clearCrosshairPosition()
}

function hide() {
  active.value = null
  byKeyboard.value = false
  chart?.clearCrosshairPosition()
}

function onPointer(event: PointerEvent) {
  if (!chart) return
  const left = (event.currentTarget as HTMLElement).getBoundingClientRect().left
  const logical = chart.timeScale().coordinateToLogical(event.clientX - left - axisWidth())
  byKeyboard.value = false
  if (logical !== null) show(Math.round(logical))
}

function onKey(event: KeyboardEvent) {
  const current = active.value ?? props.candles.length - 1
  const target = { ArrowLeft: active.value === null ? current : current - 1, ArrowRight: current + 1, Home: 0, End: lastIndex.value }[event.key]
  if (event.key === 'Escape') hide()
  if (target === undefined) return
  event.preventDefault()
  byKeyboard.value = true
  show(target)
}

const money = (value: number) => formatMoney(value, { currency: props.currency })
const STEP_TEXT: Record<CandleStep, string> = { day: '', week: 'Semana até ', month: 'Mês até ' }

const balloon = computed(() => {
  if (active.value === null) return null
  const candle = props.candles[active.value]
  if (!candle) {
    const { range } = props
    return range ? { title: `${range.title}, ${range.text}`, rows: [['De', money(range.lower)], ['Até', money(range.upper)]] } : null
  }
  const title = `${STEP_TEXT[props.step]}${formatDay(candle.date)}`
  if (!props.advanced) return { title, rows: [['Preço', money(candle.close)]] }
  const lines = (props.lines ?? []).flatMap((line) => {
    const value = line.values[active.value!]
    return value == null ? [] : [[line.label, line.key === 'rsi_14' ? formatNumber(value, 0) : axisNumber(value)]]
  })
  return {
    title,
    rows: [['Abriu', money(candle.open)], ['Máxima', money(candle.high)], ['Mínima', money(candle.low)], ['Fechou', money(candle.close)], ...lines],
  }
})
const spoken = computed(() => (byKeyboard.value && balloon.value
  ? `${balloon.value.title}: ${balloon.value.rows.map(row => row.join(' ')).join(', ')}`
  : ''))

// ---------- Ciclo de vida ----------
onMounted(() => {
  chart = createChart(container.value!, { autoSize: true, ...chartOptions() })
  draw()
  chart.timeScale().subscribeSizeChange(() => {
    const { fontSize } = chartOptions().layout
    // Só quando a escala da tela muda: aplicar de novo mexe no tamanho do eixo, que chama isto outra vez.
    if (chart && chart.options().layout.fontSize !== fontSize) chart.applyOptions({ layout: { fontSize } })
    chart?.timeScale().setVisibleLogicalRange({ from: -0.5, to: props.candles.length + slots.value - 0.5 })
    hide()
  })
})
onBeforeUnmount(() => {
  chart?.remove()
  chart = null
})

watch(() => [props.candles, props.range, props.lines, props.advanced, props.hollowUp], () => {
  hide()
  draw()
})
watch(colors, () => {
  // As linhas de 30 e 70 guardam a cor de quando nasceram.
  if (rsi.value) draw()
  recolor()
})
</script>

<template>
  <div
    class="relative touch-pan-y rounded-option"
    role="group"
    aria-roledescription="gráfico"
    :aria-label="`${props.label}. Use as setas para ler os valores.`"
    tabindex="0"
    @keydown="onKey"
    @blur="hide"
    @pointermove="onPointer"
    @pointerdown="onPointer"
    @pointerleave="hide"
    @pointercancel="hide"
  >
    <div
      ref="container"
      class="pointer-events-none size-full"
      aria-hidden="true"
    />
    <span
      v-if="props.range"
      class="pointer-events-none absolute right-0 bottom-[0.3125rem] text-sm text-dimmed"
      aria-hidden="true"
    >{{ props.range.text }}</span>
    <div
      v-if="balloon"
      class="ic-float pointer-events-none absolute top-1 z-10 min-w-36 px-3 py-2 text-sm"
      :style="activeX > (container?.clientWidth ?? 0) / 2 ? { right: `calc(100% - ${activeX - 12}px)` } : { left: `${activeX + 12}px` }"
      aria-hidden="true"
    >
      <p class="font-semibold">
        {{ balloon.title }}
      </p>
      <p
        v-for="row in balloon.rows"
        :key="row[0]"
        class="flex justify-between gap-3 whitespace-nowrap"
      >
        <span class="text-toned">{{ row[0] }}</span>
        <span class="num">{{ row[1] }}</span>
      </p>
    </div>
    <p
      class="sr-only"
      aria-live="polite"
    >
      {{ spoken }}
    </p>
  </div>
</template>
