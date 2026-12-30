<script setup lang="ts">
import type { RuleChange } from '~/utils/rule-changes'

/** Linha da lista de Mudanças, dentro de `ic-panel`. A linha inteira é o link. */
const props = defineProps<{ change: RuleChange }>()
</script>

<template>
  <NuxtLink
    :to="`/mudancas/${props.change.id}`"
    class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3.5 border-t border-line px-4 py-3.5 -outline-offset-2! first:rounded-t-[13px] first:border-t-0 last:rounded-b-[13px] hover:bg-surface-2 md:px-5"
  >
    <span>
      <span class="block font-semibold">{{ props.change.title }}</span>
      <ChangesEffectiveBadge
        class="mt-2"
        :change="props.change"
      />
    </span>
    <UIcon
      name="i-ph-caret-right-bold"
      class="size-4"
      aria-hidden="true"
    />
  </NuxtLink>
</template>
