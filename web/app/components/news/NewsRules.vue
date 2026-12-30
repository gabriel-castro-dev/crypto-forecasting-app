<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import type { NewsContext } from '~/composables/useMarketNews'
import { mayAffectLabel, ruleChangeImpact, sortRuleChanges } from '~/utils/rule-changes'

/** Mudanças de regra aprovadas, da mais próxima para a mais distante. `limit` é o resumo de Tudo. */
const props = defineProps<{ context: NewsContext, limit?: number }>()

const { positions, classes } = props.context
const fixedIncome = usePortfolioFixedIncome()
const rows = computed(() => sortRuleChanges(ruleChanges).slice(0, props.limit).map((change) => {
  const { symbols, papers } = ruleChangeImpact(change, { positions: positions.value, papers: fixedIncome.data.value?.papers })
  const kinds = new Set([...symbols.map(symbol => classes.value.get(symbol)), ...papers.map(() => 'fixed_income' as const)])
  const names = [...symbols, ...papers]
  return { change, effect: names.length ? `${mayAffectLabel(names)}.` : '', assetClass: kinds.size === 1 ? [...kinds][0] : null }
}))
</script>

<template>
  <ul>
    <ChangesChangeRow
      v-for="row in rows"
      :key="row.change.id"
      v-bind="row"
      :compact="props.limit !== undefined"
    />
  </ul>
</template>
