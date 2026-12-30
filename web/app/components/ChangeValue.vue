<script setup lang="ts">
import { NO_DATA, spokenChange } from '~/utils/br-format'
import { arrowOf, formatPercent, toneOf } from '~/utils/format'

/** Variação em %: seta, sinal e cor, nunca só a cor. Zero não tem seta; sem dado diz "Sem dado". */
const props = withDefaults(defineProps<{
  value: number | null | undefined
  decimals?: number
}>(), { decimals: 2 })

// "-0,001%" aparece como 0,00%: arredondar antes evita seta sem variação.
const rounded = computed(() => (props.value == null ? null : Number(props.value.toFixed(props.decimals)) || 0))
const tone = computed(() => toneOf(rounded.value))
const text = computed(() => formatPercent(rounded.value, props.decimals))
</script>

<template>
  <span
    v-if="rounded === null || tone === null"
    class="text-toned"
  >{{ NO_DATA }}</span>
  <span
    v-else
    class="num whitespace-nowrap"
    :class="{ 'font-[550] text-rise': tone === 'up', 'font-[550] text-fall': tone === 'down' }"
  >
    <span aria-hidden="true"><template v-if="tone !== 'flat'">{{ arrowOf(rounded) }}&nbsp;</template>{{ text }}</span>
    <span class="sr-only">{{ spokenChange(rounded, text) }}</span>
  </span>
</template>
