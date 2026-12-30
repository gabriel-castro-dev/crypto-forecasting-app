<script setup lang="ts">
import { MAIN_NAV, PROFILE_NAV, isNavActive } from '~/utils/nav'

/** Barra inferior do celular, até 767 px. */
const route = useRoute()
const items = [...MAIN_NAV, PROFILE_NAV]
</script>

<template>
  <nav
    aria-label="Principal"
    class="fixed inset-x-0 bottom-0 z-30 grid auto-cols-fr grid-flow-col bg-nav px-1.5 pt-1.5 pb-[calc(6px+env(safe-area-inset-bottom))] text-nav-text md:hidden"
  >
    <AppNavLink
      v-for="item in items"
      :key="item.to"
      bar
      :item="item"
      :label="item.label"
      :active="isNavActive(item, route.path)"
    />
  </nav>
</template>
