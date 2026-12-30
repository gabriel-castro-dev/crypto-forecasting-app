<script setup lang="ts">
import type { OrderState } from '~/types/orders'
import { STATE_LOOK } from '~/utils/orders'

const props = defineProps<{ state: OrderState }>()
</script>

<template>
  <UBadge
    color="neutral"
    variant="outline"
    :icon="STATE_LOOK[props.state].icon"
    :label="STATE_LOOK[props.state].label"
  />
</template>
