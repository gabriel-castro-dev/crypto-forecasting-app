<script setup lang="ts">
import { useElementSize } from '@vueuse/core'
import type { SessionNumbers } from '~/types/news'
import { dayLine } from '~/utils/day-line'
import { formatPercent, toneOf } from '~/utils/format'
import { heaviestOfMine } from '~/utils/market-day'
import { rem, rootScale } from '~/utils/scale'

/**
 * O dia em uma linha, do vermelho ao verde. Em cima, os extremos da bolsa; embaixo, os papéis da
 * pessoa; o sol é o Ibovespa. O ponto marca o lugar exato, e um fio o liga à etiqueta.
 */
const props = defineProps<{ numbers: SessionNumbers }>()

const box = useTemplateRef<HTMLElement>('box')
const { width: screenWidth } = useElementSize(box)
const width = computed(() => screenWidth.value / rootScale())
const height = computed(() => (mine.value.length ? 156 : 96))

/** Alturas: a linha, a base das etiquetas de cima e o topo das de baixo. */
const [LINE, ABOVE, BELOW] = [82, 58, 106]

const index = computed(() => props.numbers.ibovespa?.change_pct ?? null)
const mine = computed(() => heaviestOfMine(props.numbers.portfolio))
const chart = computed(() => (width.value
  ? dayLine({ market: [...props.numbers.gainers, ...props.numbers.losers], mine: mine.value, index: index.value }, width.value)
  : null))
const threads = computed(() => {
  if (!chart.value) return []
  const { market, mine, index } = chart.value
  return [
    ...[...market, ...(index ? [index] : [])].map(({ x, labelX }) => `M${x} ${LINE}V${LINE - 8}L${labelX} ${ABOVE}`),
    ...mine.map(({ x, labelX }) => `M${x} ${LINE}V${LINE + 8}L${labelX} ${BELOW}`),
  ]
})
const tone = computed(() => ({ up: 'text-rise', down: 'text-fall', flat: '' })[toneOf(index.value) ?? 'flat'])
</script>

<template>
  <div
    ref="box"
    class="relative"
    :style="{ height: rem(height) }"
  >
    <template v-if="chart">
      <div aria-hidden="true">
        <svg
          :viewBox="`0 0 ${width} ${height}`"
          class="absolute inset-0 size-full overflow-visible"
          fill="none"
        >
          <path
            v-for="thread in threads"
            :key="thread"
            :d="thread"
            stroke="var(--ic-line-2)"
            opacity="0.75"
          />
        </svg>
        <span
          class="absolute h-1.5 -translate-y-1/2 rounded-l-[3px] bg-fall-bar"
          :style="{ left: rem(chart.start), width: rem(chart.zero - chart.start), top: rem(LINE) }"
        />
        <span
          class="absolute right-0 h-1.5 -translate-y-1/2 rounded-r-[3px] bg-rise-bar"
          :style="{ left: rem(chart.zero), top: rem(LINE) }"
        />
        <span
          v-for="item in [...chart.market, ...chart.mine]"
          :key="`${item.symbol}:${item.labelX}`"
          class="absolute size-2.5 -translate-1/2 rounded-full border-2 border-(--ic-bg) bg-(--ic-line)"
          :style="{ left: rem(item.x), top: rem(LINE) }"
        />
        <span
          v-if="chart.index"
          class="absolute size-6 -translate-1/2 rounded-full border-2 border-(--ic-bg) bg-sun shadow-[0_0_0_8px_var(--ic-halo)]"
          :style="{ left: rem(chart.index.x), top: rem(LINE) }"
        />
      </div>

      <h3
        id="linha-bolsa"
        class="absolute top-1 left-0 text-base leading-[1.2] font-semibold"
      >
        Na bolsa
      </h3>
      <p
        v-if="chart.index && index !== null"
        class="absolute top-0 flex -translate-x-1/2 gap-[0.4375rem] text-[1.09375rem] leading-[1.6875rem] font-bold whitespace-nowrap"
        :style="{ left: rem(chart.index.labelX) }"
      >
        Ibovespa <span :class="tone">{{ formatPercent(index) }}</span>
      </p>
      <ul aria-labelledby="linha-bolsa">
        <li
          v-for="item in chart.market"
          :key="item.symbol"
          class="absolute top-0 w-[4.625rem] -translate-x-1/2"
          :style="{ left: rem(item.labelX) }"
        >
          <NewsMover
            :symbol="item.symbol"
            :asset-class="item.asset_class"
            :pct="item.change_pct"
          />
        </li>
      </ul>

      <template v-if="chart.mine.length">
        <h3
          id="linha-carteira"
          class="absolute top-[6.875rem] left-0 text-base leading-[1.2] font-semibold"
        >
          Na sua carteira
        </h3>
        <ul aria-labelledby="linha-carteira">
          <li
            v-for="item in chart.mine"
            :key="item.symbol"
            class="absolute w-[4.625rem] -translate-x-1/2"
            :style="{ left: rem(item.labelX), top: rem(BELOW) }"
          >
            <NewsMover
              :symbol="item.symbol"
              :asset-class="item.asset_class"
              :pct="item.change_pct"
            />
          </li>
        </ul>
      </template>
    </template>
  </div>
</template>
