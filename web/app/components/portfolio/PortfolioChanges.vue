<script setup lang="ts">
import type { Summary } from '~/types/portfolio'
import { whatChanged } from '~/utils/what-changed'

/** "O que mudou no seu dinheiro". Espera proventos e sinais para a lista não pular. */
const props = defineProps<{ summary: Summary }>()

const income = usePortfolioIncome()
const signals = usePortfolioSignals()
const waiting = computed(() => income.phase.value === 'loading' || signals.phase.value === 'loading')
const incomplete = computed(() => [income, signals].some(source => source.phase.value !== 'ready'))
const items = computed(() => whatChanged({
  summary: props.summary,
  received: income.data.value?.received ?? [],
  signals: signals.data.value ?? [],
}))
</script>

<template>
  <section :aria-busy="waiting">
    <h2 class="ic-h2 mb-3">
      O que mudou no seu dinheiro
    </h2>
    <div class="ic-panel">
      <div
        v-if="waiting"
        class="grid gap-6 p-5"
        aria-hidden="true"
      >
        <USkeleton
          v-for="i in 3"
          :key="i"
          class="h-9 w-full"
        />
      </div>
      <template v-else-if="items.length">
        <InfoRow
          v-for="item in items"
          :key="item.symbol"
          :icon="item.icon"
          :title="item.title"
          :to="item.to"
          arrow
        >
          <PersonalText :parts="item.detail" />
        </InfoRow>
      </template>
      <p
        v-else
        class="px-5 py-4 text-toned"
      >
        {{ incomplete ? 'Nenhum ativo mexeu muito com sua carteira. Proventos e sinais não puderam ser conferidos agora.' : 'Nada importante mudou no último pregão.' }}
      </p>
    </div>
  </section>
</template>
