<script setup lang="ts">
import type { PortfolioEffect } from '~/utils/market-day'

/** "A sua parte na bolsa subiu 0,26%: +R$ 106,48." Com valores ocultos, fica só a porcentagem. */
const props = defineProps<{ effect: PortfolioEffect }>()

const { hidden } = useHiddenValues()
const money = computed(() => (hidden.value ? null : props.effect.change))
</script>

<template>
  <span>{{ props.effect.text }}<template v-if="money">: <b
    class="font-bold"
    :class="money > 0 ? 'text-rise' : 'text-fall'"
  ><MoneyValue
    :value="money"
    personal
    sign
    :decimals="2"
  /></b></template><template v-if="props.effect.pct">{{ money ? ` (${props.effect.pct})` : `: ${props.effect.pct}` }}</template>.</span>
</template>
