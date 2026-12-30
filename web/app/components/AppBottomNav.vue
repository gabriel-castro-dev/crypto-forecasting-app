<script setup lang="ts">
import { MAIN_NAV, PROFILE_NAV, isNavActive } from '~/utils/nav'

/** Barra inferior do celular, até 767 px. */
const route = useRoute()
const items = [...MAIN_NAV, PROFILE_NAV]
</script>

<template>
  <nav
    aria-label="Principal"
    class="fixed inset-x-0 bottom-0 z-30 grid auto-cols-fr grid-flow-col border-t border-line bg-nav px-1 pt-1.5 pb-[calc(6px+env(safe-area-inset-bottom))] md:hidden"
  >
    <NuxtLink
      v-for="item in items"
      :key="item.to"
      :to="item.to"
      class="grid min-h-[52px] content-center justify-items-center gap-[3px] rounded-control text-xs"
      :class="isNavActive(item, route.path) ? 'bg-selected font-semibold text-default' : 'font-medium text-toned'"
      :aria-current="isNavActive(item, route.path) ? 'page' : undefined"
    >
      <UIcon
        :name="item.icon"
        class="size-5"
        aria-hidden="true"
      />
      {{ item.label }}
    </NuxtLink>
  </nav>
</template>
