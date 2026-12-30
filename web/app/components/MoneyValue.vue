<script setup lang="ts">
import { formatMoney, hiddenMoney, type Currency } from '~/utils/br-format'

/** Dinheiro. `personal` marca o valor que é da pessoa e some com "Ocultar valores". */
const props = withDefaults(defineProps<{
  value: number | null | undefined
  currency?: Currency
  personal?: boolean
  sign?: boolean
  decimals?: number
}>(), { currency: 'BRL', personal: false, sign: false, decimals: undefined })

const { hidden } = useHiddenValues()
const isHidden = computed(() => props.personal && hidden.value)
</script>

<template>
  <span class="num whitespace-nowrap">
    <template v-if="isHidden">
      <span aria-hidden="true">{{ hiddenMoney(props.currency) }}</span>
      <span class="sr-only">valor oculto</span>
    </template>
    <template v-else>{{ formatMoney(props.value, { currency: props.currency, sign: props.sign, decimals: props.decimals }) }}</template>
  </span>
</template>
