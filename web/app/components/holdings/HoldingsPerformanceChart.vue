<script setup lang="ts">
import type { PerformancePoint } from '~/types/portfolio'
import { formatDay } from '~/utils/br-format'
import { chartColorVar } from '~/utils/chart-colors'
import { formatPercent } from '~/utils/format'
import { performanceChart, PERFORMANCE_SERIES } from '~/utils/line-chart'
import { rem } from '~/utils/scale'

/** Bolsa, CDI e Ibovespa em % acumulada. As medidas saem de `utils/line-chart.ts`. */
const props = defineProps<{ points: PerformancePoint[], label: string }>()

const box = useTemplateRef<HTMLElement>('box')
const { width, active, listeners } = useChartPointer(box, () => props.points.length, x => chart.value?.indexAt(x) ?? 0)
const height = computed(() => (width.value < 500 ? 260 : 340))
const chart = computed(() => (width.value ? performanceChart(props.points, width.value, height.value) : null))

const point = computed(() => (active.value === null ? null : props.points[active.value] ?? null))
const reading = computed(() => {
  const now = point.value
  return now && PERFORMANCE_SERIES.flatMap(style => (now[style.key] == null ? [] : [{ ...style, text: formatPercent(now[style.key], 1) }]))
})
const spoken = computed(() => (point.value ? `${formatDay(point.value.date)}: ${reading.value?.map(row => `${row.label} ${row.text}`).join(', ')}` : ''))
const tipX = computed(() => {
  if (!chart.value || active.value === null) return 0
  const x = chart.value.x(active.value)
  // O balão tem 176 px: perto da borda direita, passa para o outro lado do ponto.
  return x + 188 > width.value ? Math.max(0, x - 188) : x + 12
})
</script>

<template>
  <div
    ref="box"
    tabindex="0"
    role="img"
    :aria-label="props.label"
    class="relative w-full touch-pan-y overflow-hidden rounded-option"
    :style="{ height: rem(height) }"
    v-on="listeners"
  >
    <svg
      v-if="chart"
      :viewBox="`0 0 ${width} ${height}`"
      :width="rem(width)"
      :height="rem(height)"
      class="ic-chart block text-xs"
      aria-hidden="true"
    >
      <g
        v-for="tick in chart.ticks"
        :key="tick.value"
      >
        <line
          :x1="chart.area.left"
          :x2="chart.area.right"
          :y1="tick.y"
          :y2="tick.y"
          :stroke="tick.value === 0 ? 'var(--ic-border-strong)' : chartColorVar('grid')"
        />
        <text
          :x="chart.area.left - 6"
          :y="tick.y + 4"
          text-anchor="end"
          class="fill-(--ic-text-2)"
        >{{ tick.text }}</text>
      </g>
      <text
        v-for="date in chart.dates"
        :key="`${date.text}${date.x}`"
        :x="date.x"
        :y="height - 6"
        text-anchor="middle"
        class="fill-(--ic-text-2)"
      >{{ date.text }}</text>
      <line
        v-if="active !== null"
        :x1="chart.x(active)"
        :x2="chart.x(active)"
        :y1="chart.area.top"
        :y2="chart.area.bottom"
        stroke="var(--ic-text-2)"
      />
      <g
        v-for="line in [...chart.lines].reverse()"
        :key="line.key"
      >
        <path
          :d="line.path"
          fill="none"
          :stroke="chartColorVar(line.color)"
          :stroke-width="line.width"
          :stroke-dasharray="line.dash"
          stroke-linejoin="round"
        />
        <circle
          :cx="active !== null && point?.[line.key] != null ? chart.x(active) : line.end.x"
          :cy="active !== null && point?.[line.key] != null ? chart.y(point[line.key]!) : line.end.y"
          r="4.5"
          :fill="chartColorVar(line.color)"
          stroke="var(--ic-surface)"
          stroke-width="2"
        />
        <template v-if="chart.labelsBeside">
          <text
            :x="chart.area.right + 12"
            :y="line.labelY - 3"
            class="fill-(--ic-text-2) text-sm"
          >{{ line.label }}</text>
          <text
            :x="chart.area.right + 12"
            :y="line.labelY + 15"
            class="fill-(--ic-text) text-base font-bold"
          >{{ formatPercent(line.end.value, 1) }}</text>
        </template>
      </g>
    </svg>

    <div
      v-if="point"
      class="ic-float pointer-events-none absolute top-2 w-44 px-3 py-2 text-sm"
      :style="{ left: rem(tipX) }"
      aria-hidden="true"
    >
      <p class="font-semibold">
        {{ formatDay(point.date) }}
      </p>
      <p
        v-for="row in reading"
        :key="row.key"
        class="flex items-center gap-2"
      >
        <span
          class="size-2.5 rounded-[3px]"
          :style="{ background: chartColorVar(row.color) }"
        />
        <span class="mr-auto text-toned">{{ row.label }}</span>
        <span class="num">{{ row.text }}</span>
      </p>
    </div>
  </div>
  <dl
    v-if="chart && !chart.labelsBeside"
    class="mt-3 grid grid-cols-3 gap-2"
  >
    <div
      v-for="line in chart.lines"
      :key="line.key"
    >
      <dt class="text-sm text-toned">
        {{ line.label }}
      </dt>
      <dd class="font-bold">
        {{ formatPercent(line.end.value, 1) }}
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
