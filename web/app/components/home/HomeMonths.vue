<script setup lang="ts">
import type { Wealth } from '~/types/portfolio'
import { monthsNote, startNote, toMonthBars } from '~/utils/home'

/** Quanto rendeu em cada mês, contando os proventos. */
const props = defineProps<{
  wealth: Wealth
  isMobile: boolean
  /** Com poucos papéis as barras ocupam o espaço que sobra ao lado. */
  tall: boolean
}>()

const MOBILE_COUNT = 6
const { hidden } = useHiddenValues()
const bars = computed(() => toMonthBars(props.wealth.months))
const note = computed(() => monthsNote(props.wealth, { hidden: hidden.value, shown: props.isMobile ? MOBILE_COUNT : bars.value.length }))
</script>

<template>
  <section aria-labelledby="rendeu-no-mes">
    <h2
      id="rendeu-no-mes"
      class="ic-h2 mb-2"
    >
      Quanto rendeu em cada mês
    </h2>
    <MonthBars
      :months="bars"
      :height="props.tall && !props.isMobile ? 290 : 196"
      :start-note="props.wealth.months.filter(month => !month.exists).length > 1 ? startNote(props.wealth) : ''"
      :mobile-count="MOBILE_COUNT"
    />
    <p class="ic-meta mt-3.5 text-pretty">
      {{ note }}
    </p>
  </section>
</template>
