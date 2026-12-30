<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'

/** Abas que são links (`?aba=`): Tab e Enter, e o endereço guarda onde a pessoa está. */
const props = defineProps<{
  label: string
  items: readonly { label: string, to: RouteLocationRaw, active: boolean }[]
}>()
</script>

<template>
  <nav
    :aria-label="props.label"
    class="mb-5 flex justify-between gap-1 overflow-x-auto border-b border-line [scrollbar-width:none] md:mb-6 md:justify-start"
  >
    <NuxtLink
      v-for="item in props.items"
      :key="item.label"
      :to="item.to"
      class="flex min-h-[46px] items-center border-b-2 px-1 text-[0.9375rem] whitespace-nowrap -outline-offset-2! md:px-3.5 md:text-base"
      :class="item.active ? 'border-primary font-semibold text-default' : 'border-transparent font-medium text-toned hover:text-default'"
      :aria-current="item.active ? 'page' : undefined"
    >
      {{ item.label }}
    </NuxtLink>
  </nav>
</template>
