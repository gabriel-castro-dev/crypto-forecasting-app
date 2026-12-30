<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import type { NewsContext } from '~/composables/useMarketNews'
import { type RuleChange, mayAffectLabel, ruleChangeImpact, sortRuleChanges } from '~/utils/rule-changes'

/** Mudanças de regra aprovadas, da mais próxima para a mais distante. `limit` é o resumo de Tudo. */
const props = defineProps<{ context: NewsContext, limit?: number }>()

const { positions, classes } = props.context
const fixedIncome = usePortfolioFixedIncome()
const impactOf = (change: RuleChange) => ruleChangeImpact(change, { positions: positions.value, papers: fixedIncome.data.value?.papers })
/** Na mesma data, primeiro o que fala de algo que a pessoa tem. */
function relevance(change: RuleChange): number {
  const { mayAffect, spared } = impactOf(change)
  return mayAffect ? 0 : spared.length ? 1 : change.affects.crypto_mode ? 3 : 2
}
const sorted = computed(() => sortRuleChanges(ruleChanges)
  .sort((a, b) => (a.effective_date === b.effective_date ? relevance(a) - relevance(b) : 0)))

const rows = computed(() => sorted.value.slice(0, props.limit).map((change) => {
  const { symbols, papers, spared } = impactOf(change)
  const kinds = new Set([...symbols.map(symbol => classes.value.get(symbol)), ...papers.map(() => 'fixed_income' as const)])
  const names = [...symbols, ...papers]
  return { change, effect: names.length ? `${mayAffectLabel(names)}.` : spared.length ? 'O que você já tem não muda.' : '', assetClass: kinds.size === 1 ? [...kinds][0] : null }
}))
</script>

<template>
  <ul :class="props.limit === undefined ? 'grid grid-cols-[minmax(0,1fr)] big:grid-cols-2 big:gap-x-14 big:*:nth-2:border-t-0' : ''">
    <ChangesChangeRow
      v-for="row in rows"
      :key="row.change.id"
      v-bind="row"
      :compact="props.limit !== undefined"
    />
  </ul>
</template>
