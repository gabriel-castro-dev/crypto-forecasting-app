<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import type { NewsContext } from '~/composables/useMarketNews'
import { effectiveLabel, mayAffectLabel, ruleChangeImpact, sortRuleChanges } from '~/utils/rule-changes'

/** Mudanças de regra aprovadas, da mais próxima para a mais distante. Os textos já vêm no site. */
const props = defineProps<{ context: NewsContext, limit?: number }>()

const { positions, classes } = props.context
const rows = computed(() => sortRuleChanges(ruleChanges).slice(0, props.limit).map((change) => {
  const { symbols } = ruleChangeImpact(change, { positions: positions.value })
  const kinds = new Set(symbols.map(symbol => classes.value.get(symbol)))
  return {
    change,
    detail: symbols.length ? `${mayAffectLabel(symbols)}.${props.limit ? '' : ` ${effectiveLabel(change)}.`}` : `${effectiveLabel(change)}.`,
    // A cor só entra quando a regra é de uma classe só.
    assetClass: kinds.size === 1 ? [...kinds][0] : null,
  }
}))
</script>

<template>
  <ul>
    <TileRow
      v-for="{ change, detail, assetClass } in rows"
      :key="change.id"
      :to="`/mudancas/${change.id}`"
      :title="change.title"
      :date="change.effective_date"
      :asset-class="assetClass"
    >
      <p class="text-sm">
        {{ detail }}
      </p>
    </TileRow>
  </ul>
</template>
