<script setup lang="ts">
import type { Market } from '~/types/api'

/** Simular e Preparar ordem. Os botões aparecem sozinhos quando a tela de nova ordem existir. */
const props = defineProps<{ market: Market, symbol: string }>()

const NEW_ORDER = '/ordens/nova'
const available = useRouteExists(NEW_ORDER)

const target = (modo: 'simular' | 'preparar') => ({ path: NEW_ORDER, query: { market: props.market, symbol: props.symbol, modo } })
</script>

<template>
  <div
    v-if="available"
    class="flex gap-2.5 max-md:w-full max-md:*:flex-1"
  >
    <UButton
      :to="target('simular')"
      icon="i-lucide-flask-conical"
      label="Simular"
    />
    <!-- Cripto só tem simulação. -->
    <UButton
      v-if="props.market === 'b3'"
      :to="target('preparar')"
      color="neutral"
      variant="outline"
      label="Preparar ordem"
    />
  </div>
</template>
