<script setup lang="ts">
import { formatPercent, toneOf } from '~/utils/format'

/**
 * "Ibovespa +0,21%, dólar −0,35%. Ver o dia", embaixo da data dos valores. É apoio: enquanto carrega,
 * em falha ou quando o pregão não é o dos valores da tela, a linha não aparece.
 */
const props = defineProps<{
  /** Pregão dos valores mostrados no Início. */
  sessionDate?: string | null
}>()

const { data } = useMarketIndexes()
const index = computed(() => (data.value && data.value.session_date === props.sessionDate ? data.value.ibovespa.change_pct ?? null : null))
const dollar = computed(() => data.value?.dollar?.change_pct ?? null)
const tone = computed(() => ({ up: 'text-rise', down: 'text-fall', flat: '' })[toneOf(index.value) ?? 'flat'])
</script>

<template>
  <NuxtLink
    v-if="index !== null"
    to="/noticias"
    class="inline-flex min-h-11 items-center gap-2 justify-self-start rounded-option"
  >
    <UIcon
      name="i-ph-newspaper-bold"
      class="size-5 shrink-0"
      aria-hidden="true"
    />
    <!-- O dólar tem sinal, mas não tem cor: subir ou cair não é ganho nem perda para todo mundo. -->
    <span>Ibovespa <b
      class="num font-semibold"
      :class="tone"
    >{{ formatPercent(index) }}</b><template v-if="dollar !== null">, dólar <b class="num font-semibold">{{ formatPercent(dollar) }}</b></template>. <span class="ic-link ml-1">Ver o dia</span></span>
  </NuxtLink>
</template>
