<script setup lang="ts">
import type { NavItem } from '~/utils/nav'

/**
 * Item do menu, com o nome sempre embaixo do ícone. `bar` é a barra do celular. A troca do item
 * atual não anima: no meio do caminho entre as duas cores o texto ficaria sem contraste.
 */
const props = withDefaults(defineProps<{
  item: NavItem
  label: string
  /** Nome falado, quando o texto visível não diz o que é. */
  spoken?: string
  active?: boolean
  bar?: boolean
}>(), { spoken: undefined, active: false, bar: false })
</script>

<template>
  <NuxtLink
    :to="props.item.to"
    class="flex shrink-0 flex-col items-center justify-center font-semibold"
    :class="[
      props.bar ? 'h-[3.875rem] gap-0.5 rounded-xl text-[0.875rem]' : 'h-[4.25rem] w-[5.5rem] gap-[3px] rounded-panel text-xs',
      props.active ? 'bg-nav-active text-on-nav-active' : 'hover:bg-nav-hover',
    ]"
    :aria-current="props.active ? 'page' : undefined"
    :aria-label="props.spoken"
  >
    <UIcon
      :name="props.active ? props.item.activeIcon : props.item.icon"
      :class="props.bar ? 'size-6' : 'size-[1.625rem]'"
      aria-hidden="true"
    />
    <span class="max-w-full truncate">{{ props.label }}</span>
  </NuxtLink>
</template>
