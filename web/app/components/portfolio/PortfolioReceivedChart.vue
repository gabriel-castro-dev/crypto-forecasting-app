<script setup lang="ts">
import { chartColorVar } from '~/utils/chart-colors'
import { formatMoney } from '~/utils/br-format'
import { formatNumber } from '~/utils/format'
import { monthColumns } from '~/utils/line-chart'

/** Proventos recebidos por mês, em reais. Quem usa troca por uma frase com valores ocultos. */
const props = defineProps<{ months: number[], label: string }>()

const HEIGHT = 220
const box = useTemplateRef<HTMLElement>('box')
const { width, active, listeners } = useChartPointer(box, () => props.months.length, x => chart.value?.indexAt(x) ?? 0)
const chart = computed(() => (width.value ? monthColumns(props.months, width.value, HEIGHT) : null))
const column = computed(() => (active.value === null ? null : chart.value?.columns[active.value] ?? null))
const reading = computed(() => (column.value ? `${column.value.month}: ${formatMoney(column.value.value, { decimals: 2 })}` : ''))
</script>

<template>
  <div
    ref="box"
    tabindex="0"
    role="img"
    :aria-label="props.label"
    class="relative w-full touch-pan-y overflow-hidden rounded-option"
    :style="{ height: `${HEIGHT}px` }"
    v-on="listeners"
  >
    <svg
      v-if="chart"
      :width="width"
      :height="HEIGHT"
      class="block text-xs"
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
          :stroke="chartColorVar('grid')"
        />
        <text
          :x="chart.area.left - 6"
          :y="tick.y + 4"
          text-anchor="end"
          class="fill-(--ic-text-3)"
        >{{ formatNumber(tick.value, 0) }}</text>
      </g>
      <g
        v-for="(item, i) in chart.columns"
        :key="i"
      >
        <!-- Cantos de cima arredondados; a base fica reta no eixo. -->
        <path
          v-if="item.value > 0"
          :d="`M${item.left} ${chart.area.bottom}V${Math.min(item.top + 4, chart.area.bottom)}q0 -4 4 -4h${item.width - 8}q4 0 4 4V${chart.area.bottom}Z`"
          :fill="chartColorVar('c1')"
          :opacity="active === null || active === i ? 1 : 0.5"
        />
        <text
          v-if="item.labelled && active === null"
          :x="item.center"
          :y="item.top - 6"
          text-anchor="middle"
          class="fill-(--ic-text) stroke-(--ic-surface) stroke-4 font-semibold [paint-order:stroke]"
        >{{ formatNumber(item.value, 0) }}</text>
        <text
          :x="item.center"
          :y="HEIGHT - 6"
          text-anchor="middle"
          class="fill-(--ic-text-3)"
        >{{ width < 420 ? item.month.charAt(0).toUpperCase() : item.month }}</text>
      </g>
    </svg>
    <p
      v-if="column"
      class="ic-float pointer-events-none absolute top-0 -translate-x-1/2 border border-line px-3 py-1.5 text-[0.8125rem] whitespace-nowrap"
      :style="{ left: `${Math.min(Math.max(column.center, 64), width - 64)}px` }"
      aria-hidden="true"
    >
      {{ reading }}
    </p>
  </div>
  <p
    class="sr-only"
    aria-live="polite"
  >
    {{ reading }}
  </p>
</template>
