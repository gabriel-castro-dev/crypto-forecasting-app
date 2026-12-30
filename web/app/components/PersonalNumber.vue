<script setup lang="ts">
import { HIDDEN, NO_DATA } from '~/utils/br-format'
import { formatNumber } from '~/utils/format'

/** Quantidade que a pessoa tem: some com "Ocultar valores". */
const props = withDefaults(defineProps<{ value: number | null | undefined, decimals?: number }>(), { decimals: 0 })
const { hidden } = useHiddenValues()
</script>

<template>
  <span class="num whitespace-nowrap">
    <template v-if="hidden">
      <span aria-hidden="true">{{ HIDDEN }}</span>
      <span class="sr-only">valor oculto</span>
    </template>
    <template v-else>{{ props.value == null ? NO_DATA : formatNumber(props.value, props.decimals) }}</template>
  </span>
</template>
