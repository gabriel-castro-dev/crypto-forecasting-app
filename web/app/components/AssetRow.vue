<script setup lang="ts">
import { NuxtLink } from '#components'
import type { RouteLocationRaw } from 'vue-router'
import type { AssetClass } from '~/types/api'
import { CLASS_LOOK } from '~/utils/asset-class'

/**
 * Linha de ativo em lista solta no fundo: código e nome, etiqueta da classe e, à direita, até duas
 * linhas do slot padrão (preço e variação). A linha inteira é o link.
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
    class="grid min-h-[4.125rem] grid-cols-[minmax(0,1fr)_3.625rem_minmax(5.75rem,auto)] items-center gap-3 border-t border-line px-0.5 py-2 -outline-offset-2! transition-colors duration-160 md:px-3.5"
    :class="props.to ? 'hover:bg-surface-2' : ''"
  >
    <span class="min-w-0">
      <span
        class="block font-bold"
        translate="no"
      >{{ props.symbol }}</span>
      <span class="block truncate text-sm leading-[1.2] text-toned">{{ props.name }}</span>
    </span>
    <ClassTag
      v-if="props.assetClass"
      class="min-w-[3.625rem]!"
      :asset-class="props.assetClass"
      :code="CLASS_LOOK[props.assetClass].label"
    />
    <span
      v-else
      aria-hidden="true"
    />
    <span class="grid justify-items-end">
      <slot />
    </span>
  </component>
</template>
