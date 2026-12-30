<script setup lang="ts">
import { NuxtLink } from '#components'
import type { RouteLocationRaw } from 'vue-router'

/** Linha com ícone, título e explicação, dentro de `ic-panel`. Com `to`, a linha inteira é o link. */
const props = withDefaults(defineProps<{
  icon: string
  title: string
  to?: RouteLocationRaw
  /** Seta à direita, no Início e em linha que abre outra tela. */
  arrow?: boolean
}>(), { to: undefined, arrow: false })
</script>

<template>
  <component
    :is="props.to ? NuxtLink : 'div'"
    :to="props.to"
    class="grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-3.5 border-t border-line px-4 py-3.5 -outline-offset-2! first:rounded-t-[13px] first:border-t-0 last:rounded-b-[13px] md:px-5"
    :class="props.to ? 'hover:bg-surface-2' : ''"
  >
    <span class="grid size-9 place-items-center rounded-control bg-surface-2 text-toned">
      <UIcon
        :name="props.icon"
        class="size-5"
        aria-hidden="true"
      />
    </span>
    <span>
      <span class="block font-semibold">{{ props.title }}</span>
      <span class="block text-sm text-toned"><slot /></span>
    </span>
    <UIcon
      v-if="props.arrow"
      name="i-ph-caret-right-bold"
      class="size-4"
      aria-hidden="true"
    />
  </component>
</template>
