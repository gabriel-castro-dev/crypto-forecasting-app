<script setup lang="ts">
import { formatPercent, toneOf } from '~/utils/format'

/** Resultado em reais e em %, com cor. Uma linha de `ic-facts`. */
const props = defineProps<{ result: number | null | undefined, pct: number | null | undefined }>()
const tone = computed(() => toneOf(props.result))
</script>

<template>
  <dt>Resultado</dt>
  <dd :class="{ 'text-rise': tone === 'up', 'text-fall': tone === 'down' }">
    <template v-if="props.result == null">
      Sem dado
    </template>
    <template v-else>
      <MoneyValue
        :value="props.result"
        :decimals="2"
        sign
        personal
      /><template v-if="props.pct != null">
        ({{ formatPercent(props.pct, 1) }})
      </template>
    </template>
  </dd>
</template>
