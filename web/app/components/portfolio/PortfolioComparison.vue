<script setup lang="ts">
import type { Summary } from '~/types/portfolio'
import { chartColorVar } from '~/utils/chart-colors'
import { compareBars, comparisonSentence, periodTitle } from '~/utils/comparison'
import { formatPercent } from '~/utils/format'

/** Resumo do ano: carteira, CDI e Ibovespa em três barras. */
const props = defineProps<{ year: NonNullable<Summary['year']> }>()

const title = computed(() => periodTitle('ytd', props.year.start_date))
const sentence = computed(() => {
  const text = comparisonSentence({ portfolio: props.year.return_pct, cdi: props.year.cdi_pct, ibov: props.year.ibov_pct })
  return `Sua carteira ${text}${text.endsWith('CDI') ? ', a referência da renda fixa' : ''}.`
})
const rows = computed(() => [
  { label: 'Sua carteira', value: props.year.return_pct, color: chartColorVar('line') },
  { label: 'CDI', value: props.year.cdi_pct, color: chartColorVar('line2') },
  ...(props.year.ibov_pct == null ? [] : [{ label: 'Ibovespa', value: props.year.ibov_pct, color: chartColorVar('line3') }]),
])
const scale = computed(() => compareBars(rows.value.map(row => row.value)))
</script>

<template>
  <section>
    <div class="mb-1 flex flex-wrap items-center justify-between gap-x-4">
      <h2 class="ic-h2">
        {{ title }}
      </h2>
      <UButton
        to="/carteira?aba=desempenho"
        variant="ghost"
        label="Ver desempenho"
      />
    </div>
    <p class="mb-4 max-w-[60ch] text-toned">
      {{ sentence }}
    </p>
    <dl class="grid gap-2.5 text-[0.9375rem]">
      <div
        v-for="(row, i) in rows"
        :key="row.label"
        class="grid grid-cols-[112px_minmax(0,1fr)_60px] items-center gap-3.5"
      >
        <dt class="flex items-center gap-2">
          <span
            class="size-3 shrink-0 rounded-[3px]"
            :style="{ background: row.color }"
            aria-hidden="true"
          />
          {{ row.label }}
        </dt>
        <dd
          class="relative h-3.5"
          aria-hidden="true"
        >
          <span
            class="absolute inset-y-0 min-w-0.5"
            :class="row.value < 0 ? 'rounded-l-[4px]' : 'rounded-r-[4px]'"
            :style="{ left: `${scale.bars[i]?.left}%`, width: `${scale.bars[i]?.width}%`, background: row.color }"
          />
          <span
            v-if="scale.zero > 0"
            class="absolute -inset-y-1.5 w-px bg-strong"
            :style="{ left: `${scale.zero}%` }"
          />
        </dd>
        <dd class="num text-right font-semibold">
          {{ formatPercent(row.value, 1) }}
        </dd>
      </div>
    </dl>
  </section>
</template>
