<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import type { NewsContext } from '~/composables/useMarketNews'
import { mayAffectLabel, ruleChangeImpact, sortRuleChanges } from '~/utils/rule-changes'

/** Mudanças de regra aprovadas, da mais próxima para a mais distante. `limit` é o resumo de Tudo. */
const props = defineProps<{ context: NewsContext, limit?: number }>()

const { positions, classes } = props.context
const rows = computed(() => sortRuleChanges(ruleChanges).slice(0, props.limit).map((change) => {
  const { symbols } = ruleChangeImpact(change, { positions: positions.value })
  const kinds = new Set(symbols.map(symbol => classes.value.get(symbol)))
  return { change, effect: symbols.length ? `${mayAffectLabel(symbols)}.` : '', assetClass: kinds.size === 1 ? [...kinds][0] : null }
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
