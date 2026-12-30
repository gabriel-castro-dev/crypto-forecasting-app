<script setup lang="ts">
import type { RuleChange } from '~/utils/rule-changes'
import { effectiveLabel } from '~/utils/rule-changes'

/** Linha da lista de Mudanças, em `<ul>`. A linha inteira é o link. */
const props = defineProps<{ change: RuleChange }>()
</script>

<template>
  <TileRow
    :to="`/mudancas/${props.change.id}`"
    :date="props.change.effective_date"
    :title="props.change.title"
  >
    {{ effectiveLabel(props.change) }}
    <template #end>
      <UIcon
        name="i-ph-caret-right-bold"
        class="size-[18px]"
        aria-hidden="true"
      />
    </template>
  </TileRow>
</template>
