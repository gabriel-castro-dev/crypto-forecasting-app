<script setup lang="ts">
import { staleLabel } from '~/utils/br-format'

/** Faixa de fechamento atrasado. Só é montada quando pode faltar um: é a única que pergunta à API. */
const props = defineProps<{ sessionDate: string }>()
const behind = useMarketDelay()
</script>

<template>
  <p
    v-if="behind"
    class="mt-3 rounded-control bg-unread px-4 py-3"
    role="status"
  >
    {{ staleLabel(props.sessionDate, behind) }}
  </p>
</template>
