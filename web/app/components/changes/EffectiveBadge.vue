<script setup lang="ts">
import type { RuleChange } from '~/utils/rule-changes'
import { effectiveLabel, isInEffect } from '~/utils/rule-changes'

/** "Vai valer em 01/01/2027" ou "Vale desde 01/01/2026". */
const props = defineProps<{ change: RuleChange }>()
</script>

<template>
  <UBadge
    color="neutral"
    variant="outline"
    :icon="isInEffect(props.change) ? 'i-ph-check-bold' : 'i-ph-calendar-dots-bold'"
    :label="effectiveLabel(props.change)"
  />
</template>
