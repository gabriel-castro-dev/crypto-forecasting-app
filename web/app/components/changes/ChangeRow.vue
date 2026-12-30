<script setup lang="ts">
import type { WealthClass } from '~/utils/asset-class'
import type { RuleChange } from '~/utils/rule-changes'
import { effectiveLabel } from '~/utils/rule-changes'

/** Linha da lista de mudanças de regra, em `<ul>`. A linha inteira é o link. */
const props = withDefaults(defineProps<{
  change: RuleChange
  /** Quando a regra pega uma classe só do que a pessoa tem. */
  assetClass?: WealthClass | null
  /** "Pode afetar KNCR11 e HGLG11." */
  effect?: string
  /** Resumo em Notícias: o efeito no lugar da data, e sem a seta. */
  compact?: boolean
}>(), { assetClass: null, effect: '', compact: false })

const label = computed(() => `${effectiveLabel(props.change)}.`)
const detail = computed(() => (props.compact ? props.effect || label.value : [label.value, props.effect].filter(Boolean).join(' ')))
</script>

<template>
  <TileRow
    :to="`/mudancas/${props.change.id}`"
    :date="props.change.effective_date"
    :asset-class="props.assetClass"
    :title="props.change.title"
  >
    <p class="text-sm">
      {{ detail }}
    </p>
    <template
      v-if="!props.compact"
      #end
    >
      <UIcon
        name="i-ph-caret-right-bold"
        class="size-[1.125rem]"
        aria-hidden="true"
      />
    </template>
  </TileRow>
</template>
