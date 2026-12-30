<script setup lang="ts">
import { collectedAt, stoppedSince } from '~/utils/news-feed'

/** De onde vêm as manchetes e de quando é a última coleta. Parada há mais de um dia, vira faixa. */
const props = defineProps<{ updatedAt?: string | null, warning?: boolean }>()

const stopped = computed(() => stoppedSince(props.updatedAt))
</script>

<template>
  <AppNotice
    v-if="props.warning && stopped"
    kind="next"
    icon="i-ph-clock-bold"
    :title="stopped"
  />
  <p
    v-else-if="!props.warning"
    class="ic-meta text-pretty"
  >
    Mostramos a manchete, o jornal e a data. A matéria abre no site do jornal. {{ stopped ? '' : collectedAt(props.updatedAt) }} <slot />
  </p>
</template>
