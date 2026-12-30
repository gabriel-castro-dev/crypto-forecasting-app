<script setup lang="ts">
import { NuxtLink } from '#components'
import type { RouteLocationRaw } from 'vue-router'
import type { AssetClass } from '~/types/api'
import { CLASS_LOOK } from '~/utils/asset-class'

/**
 * Linha de ativo para lista dentro de `ic-panel`. À direita, o slot padrão recebe até duas
 * linhas (preço e variação). A linha inteira é o link.
 */
const props = withDefaults(defineProps<{
  symbol: string
  name: string
  assetClass?: AssetClass
  to?: RouteLocationRaw
}>(), { assetClass: undefined, to: undefined })
</script>

<template>
  <component
    :is="props.to ? NuxtLink : 'div'"
    :to="props.to"
    class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 border-t border-line px-4 py-3 -outline-offset-2! first:rounded-t-[13px] first:border-t-0 last:rounded-b-[13px] md:gap-3.5 md:px-5 md:py-3.5"
    :class="props.to ? 'hover:bg-surface-2' : ''"
  >
    <span class="min-w-0">
      <span
        class="block font-semibold"
        translate="no"
      >{{ props.symbol }}</span>
      <span class="block truncate text-sm text-toned">
        {{ props.name }}<template v-if="props.assetClass"> · {{ CLASS_LOOK[props.assetClass].label }}</template>
      </span>
    </span>
    <span class="grid justify-items-end gap-0.5">
      <slot />
    </span>
  </component>
</template>
