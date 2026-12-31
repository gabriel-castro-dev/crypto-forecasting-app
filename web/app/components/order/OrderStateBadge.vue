<script setup lang="ts">
import type { OrderState } from '~/types/orders'
import { STATE_LOOK } from '~/utils/orders'

/** Situação da ordem: ícone e palavra, sem fundo. */
const props = defineProps<{ state: OrderState }>()
</script>

<template>
  <span class="inline-flex items-center gap-[0.3125rem] text-sm whitespace-nowrap text-toned">
    <UIcon
      :name="STATE_LOOK[props.state].icon"
      class="size-4 shrink-0"
      aria-hidden="true"
    />
    {{ STATE_LOOK[props.state].label }}
  </span>
</template>
