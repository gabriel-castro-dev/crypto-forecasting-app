<script setup lang="ts">
import type { Wealth, WealthDay } from '~/types/portfolio'
import { dayOf, formatDay } from '~/utils/br-format'
import { movers } from '~/utils/home'

/** O que mexeu no último pregão, em reais, da maior alta à maior queda. */
const props = defineProps<{ day: WealthDay, classes: Wealth['classes'], isMobile: boolean }>()

const items = computed(() => movers(props.day, props.isMobile ? 5 : 6))
const isToday = computed(() => props.day.session_date === dayOf(new Date()))
const note = computed(() => {
  const all = props.day.items.length
  const off = [['fixed_income', 'renda fixa'], ['fund', 'fundos']].filter(([key]) => props.classes.some(row => row.asset_class === key)).map(([, name]) => name)
  const outside = off.length > 1 ? 'Renda fixa e fundos não entram aqui.' : off[0] === 'fundos' ? 'Fundos não entram aqui.' : off.length ? 'Renda fixa não entra aqui.' : ''
  return [
    `Em reais, no pregão de ${formatDay(props.day.session_date)}.`,
    all > items.value.length ? `Os ${items.value.length} que mais pesaram, de ${all}.` : '',
    outside,
  ].filter(Boolean).join(' ')
})
</script>

<template>
  <section aria-labelledby="o-que-mexeu">
    <h2
      id="o-que-mexeu"
      class="ic-h2-2 mb-2"
    >
      {{ isToday ? 'O que mexeu hoje' : 'O que mexeu no último pregão' }}
    </h2>
    <AssetBars :items="items" />
    <p class="ic-meta mt-3.5 text-pretty">
      {{ note }}
    </p>
  </section>
</template>
