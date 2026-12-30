<script setup lang="ts">
import { formatMoney, HIDDEN, hiddenMoney, type Currency } from '~/utils/br-format'

/** Dinheiro. `personal` marca o valor que é da pessoa e some com "Ocultar valores". */
const props = withDefaults(defineProps<{
  value: number | null | undefined
  currency?: Currency
  personal?: boolean
  sign?: boolean
  decimals?: number
  /** Só o número, sem R$: coluna de tabela e barra, onde a moeda já está clara. */
  plain?: boolean
}>(), { currency: 'BRL', personal: false, sign: false, decimals: undefined, plain: false })

const { hidden } = useHiddenValues()
const text = computed(() => {
  const full = formatMoney(props.value, { currency: props.currency, sign: props.sign, decimals: props.decimals })
  return props.plain ? full.replace(/(?:US|R)\$\u00a0/, '') : full
})
const isHidden = computed(() => props.personal && hidden.value)
</script>

<template>
  <span class="num whitespace-nowrap">
    <template v-if="isHidden">
      <span aria-hidden="true">{{ props.plain ? HIDDEN : hiddenMoney(props.currency) }}</span>
      <span class="sr-only">valor oculto</span>
    </template>
    <template v-else>{{ text }}</template>
  </span>
</template>
