<script setup lang="ts">
import type { Indexer } from '~/types/portfolio'
import { INDEXERS } from '~/utils/fixed-income'
import { INDEXER_CHOICES } from '~/utils/paper-form'

/** "Como rende" e "Quanto", lado a lado. O erro fica no campo do número. */
const props = withDefaults(defineProps<{ id: string, error?: string | null, help?: string, disabled?: boolean }>(), { error: null, help: undefined, disabled: false })
const indexer = defineModel<Indexer>('indexer', { required: true })
const rate = defineModel<string>('rate', { required: true })
const items = computed(() => {
  // Papel que já veio com outro índice não perde o dele.
  const known = INDEXER_CHOICES.includes(indexer.value) ? INDEXER_CHOICES : [...INDEXER_CHOICES, indexer.value]
  return known.map(value => ({ value, label: INDEXERS[value].label }))
})
</script>

<template>
  <div class="grid gap-x-4 gap-y-3 md:grid-cols-2">
    <UFormField
      label="Como rende"
      :name="`${props.id}-indexer`"
    >
      <USelect
        v-model="indexer"
        :items="items"
        :disabled="props.disabled"
        class="w-full"
      />
    </UFormField>
    <UFormField
      label="Quanto"
      :name="`${props.id}-rate`"
      :error="props.error ?? undefined"
      :help="props.help"
    >
      <UInput
        :id="`${props.id}-rate`"
        v-model="rate"
        :name="`${props.id}-rate`"
        inputmode="decimal"
        autocomplete="off"
        :disabled="props.disabled"
        class="w-full"
        :ui="{ trailing: 'text-toned pointer-events-none', base: 'pe-28' }"
      >
        <template #trailing>
          {{ INDEXERS[indexer].unit }}
        </template>
      </UInput>
    </UFormField>
  </div>
</template>
