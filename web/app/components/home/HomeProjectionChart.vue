<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import type { WealthMonth } from '~/types/portfolio'
import { BIG_SCREEN, rem } from '~/utils/scale'
import { chartLabel, endLabels, pointRows, pointTitle, wealthChart, type WealthRange } from '~/utils/wealth-chart'

/**
 * O que a pessoa tem, o que colocou, o sol no hoje e a faixa provável. As medidas saem de
 * `utils/wealth-chart.ts`. Ponteiro, dedo e setas do teclado andam pelos mesmos pontos.
 */
const props = defineProps<{ months: readonly WealthMonth[], ranges: readonly WealthRange[] }>()

const { hidden } = useHiddenValues()
const box = useTemplateRef<HTMLElement>('box')
const { width, active, listeners } = useChartPointer(box, () => props.months.length + props.ranges.length, x => chart.value?.indexAt(x) ?? 0)
const isBig = useMediaQuery(BIG_SCREEN)
const height = computed(() => (width.value < 560 ? 236 : isBig.value ? 420 : width.value < 1000 ? 380 : 330))
const chart = computed(() => (width.value ? wealthChart({ months: props.months, ranges: props.ranges, width: width.value, height: height.value }) : null))
const ends = computed(() => endLabels(props.ranges))

const point = computed(() => (active.value === null ? null : chart.value?.points[active.value] ?? null))
const reading = computed(() => (point.value ? { title: pointTitle(point.value), rows: pointRows(point.value, hidden.value, props.ranges) } : null))
const spoken = computed(() => (reading.value ? `${reading.value.title}: ${reading.value.rows.map(row => `${row.name}, ${row.text}`).join('; ')}` : ''))

const TIP_WIDTH = 288
const tipX = computed(() => {
  if (!point.value) return 0
  const x = point.value.x
  return x + TIP_WIDTH + 14 > width.value ? Math.max(0, x - TIP_WIDTH - 14) : x + 14
})
/** O balão fica do lado oposto ao ponto, para não cobrir a linha. */
const tipBelow = computed(() => !!chart.value && !!point.value && point.value.y < (chart.value.area.top + chart.value.area.bottom) / 2)
const gradient = useId()
</script>

<template>
  <div
    ref="box"
    tabindex="0"
    role="img"
    :aria-label="`${chartLabel(props.months, props.ranges, hidden)} Use as setas para ler cada data.`"
    class="relative w-full touch-pan-y rounded-option"
    :style="{ height: rem(height) }"
    v-on="listeners"
  >
    <svg
      v-if="chart"
      :viewBox="`0 0 ${width} ${height}`"
      :width="rem(width)"
      :height="rem(height)"
      class="ic-chart block overflow-visible text-sm **:transition-none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient :id="gradient">
          <stop
            offset="0"
            stop-color="var(--ic-range-from)"
          />
          <stop
            offset="1"
            stop-color="var(--ic-range-to)"
          />
        </linearGradient>
      </defs>
      <g
        v-for="tick in chart.ticks"
        :key="tick.value"
      >
        <line
          :x1="chart.area.left"
          :x2="chart.area.right"
          :y1="tick.y"
          :y2="tick.y"
          stroke="var(--ic-grid)"
        />
        <text
          v-if="!hidden"
          :x="chart.area.left - 10"
          :y="tick.y + 5"
          text-anchor="end"
          class="fill-(--ic-text-2)"
        >{{ tick.text }}</text>
      </g>

      <path
        :d="chart.earnedArea"
        fill="var(--ic-area)"
      />
      <path
        :d="chart.investedLine"
        fill="none"
        stroke="var(--ic-line-2)"
        stroke-width="2"
        stroke-linejoin="round"
      />
      <template v-if="chart.range">
        <path
          :d="chart.range.area"
          :fill="`url(#${gradient})`"
        />
        <path
          v-for="edge in [chart.range.upper, chart.range.lower]"
          :key="edge"
          :d="edge"
          fill="none"
          stroke="var(--ic-range-edge)"
          stroke-width="1.5"
        />
        <path
          :d="chart.range.middle"
          fill="none"
          stroke="var(--ic-line)"
          stroke-width="2"
          stroke-dasharray="2 6"
          stroke-linecap="round"
        />
      </template>
      <path
        :d="chart.ownLine"
        fill="none"
        stroke="var(--ic-line)"
        stroke-width="3"
        stroke-linejoin="round"
      />
      <line
        :x1="chart.sun.x"
        :x2="chart.sun.x"
        y1="6"
        :y2="chart.area.bottom + 10"
        stroke="var(--ic-range-edge)"
      />
      <circle
        v-for="dot in chart.dots"
        :key="dot.x"
        :cx="dot.x"
        :cy="dot.y"
        r="4"
        fill="var(--ic-line)"
        stroke="var(--ic-bg)"
        stroke-width="2"
      />
      <circle
        :cx="chart.sun.x"
        :cy="chart.sun.y"
        r="20"
        fill="var(--ic-halo)"
      />
      <circle
        :cx="chart.sun.x"
        :cy="chart.sun.y"
        r="11"
        fill="var(--ic-sun)"
        stroke="var(--ic-bg)"
        stroke-width="2"
      />

      <template v-if="point">
        <line
          v-if="point !== chart.sun"
          :x1="point.x"
          :x2="point.x"
          :y1="chart.area.top"
          :y2="chart.area.bottom"
          stroke="var(--ic-text-2)"
        />
        <circle
          v-if="point !== chart.sun"
          :cx="point.x"
          :cy="point.y"
          r="6"
          fill="var(--ic-line)"
          stroke="var(--ic-bg)"
          stroke-width="2"
        />
      </template>

      <text
        v-for="date in chart.dates"
        :key="date.x"
        :x="date.x"
        :y="height - 6"
        text-anchor="middle"
        :class="date.isToday ? 'fill-(--ic-text) font-bold' : 'fill-(--ic-text-2)'"
      >{{ date.text }}</text>

      <template v-if="chart.endLabels">
        <g
          v-for="end in ends"
          :key="end.key"
          :transform="`translate(${chart.endLabels.x} ${chart.endLabels[end.key]})`"
        >
          <text
            y="-5"
            class="fill-(--ic-text-2)"
          >{{ hidden ? end.name : `${end.name}, ${end.pct}` }}</text>
          <text
            y="14"
            class="fill-(--ic-text) text-lg font-bold"
          >{{ hidden ? end.pct : end.money }}</text>
        </g>
      </template>
    </svg>

    <div
      v-if="reading"
      class="ic-float pointer-events-none absolute z-10 px-3 py-2 text-sm"
      :class="tipBelow ? 'bottom-10' : 'top-1'"
      :style="{ left: rem(tipX), width: rem(TIP_WIDTH) }"
      aria-hidden="true"
    >
      <p class="font-semibold">
        {{ reading.title }}
      </p>
      <p
        v-for="row in reading.rows"
        :key="row.key"
        class="flex justify-between gap-3"
      >
        <span class="text-toned">{{ row.name }}</span>
        <span class="num whitespace-nowrap">{{ row.text }}</span>
      </p>
    </div>
  </div>

  <dl
    v-if="chart && !chart.endLabels && ends.length"
    class="mt-2.5 grid grid-cols-3 gap-x-2"
  >
    <div
      v-for="end in ends"
      :key="end.key"
      class="row-span-2 grid grid-rows-subgrid"
    >
      <dt class="text-sm leading-[1.25] text-pretty text-toned">
        {{ end.name }}
      </dt>
      <dd class="text-[1.0625rem] font-bold">
        {{ hidden ? end.pct : end.money }}
        <span
          v-if="!hidden"
          class="block text-sm font-normal text-toned"
        >{{ end.pct }}</span>
      </dd>
    </div>
  </dl>
  <p
    class="sr-only"
    aria-live="polite"
  >
    {{ spoken }}
  </p>
</template>
