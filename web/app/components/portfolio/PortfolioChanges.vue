<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import type { Summary } from '~/types/portfolio'
import { CHANGES_OPENED_KEY, ruleChangeForHome } from '~/utils/rule-changes'
import { whatChanged } from '~/utils/what-changed'

/** "O que mudou no seu dinheiro". Espera proventos, sinais e notícias para a lista não pular. */
const props = defineProps<{ summary: Summary }>()

const income = usePortfolioIncome()
const signals = usePortfolioSignals()
const news = usePortfolioNews()
const waiting = computed(() => [income, signals, news].some(source => source.phase.value === 'loading'))
// Notícia é conteúdo de apoio: quando falta, a tela não avisa (Design.md, seção 8).
const incomplete = computed(() => [income, signals].some(source => source.phase.value !== 'ready'))
const { items: opened } = useDeviceList(CHANGES_OPENED_KEY)
const items = computed(() => whatChanged({
  summary: props.summary,
  received: income.data.value?.received ?? [],
  signals: signals.data.value ?? [],
  news: news.data.value,
  ruleChange: ruleChangeForHome(ruleChanges, { positions: props.summary.positions, opened: opened.value }),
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
