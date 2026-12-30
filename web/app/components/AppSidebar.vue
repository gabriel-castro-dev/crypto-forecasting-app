<script setup lang="ts">
import { MAIN_NAV, PROFILE_NAV, isNavActive } from '~/utils/nav'

/** Barra lateral de 104 px, a partir de 768: amarela no claro, petróleo no escuro. */
const route = useRoute()
const { name } = useAccountIdentity()

const firstName = computed(() => name.value.split(/\s+/)[0] ?? name.value)
</script>

<template>
  <aside class="hidden w-[6.5rem] shrink-0 bg-nav text-nav-text md:block">
    <div class="sticky top-0 flex h-dvh flex-col items-center overflow-y-auto py-5 [scrollbar-width:none]">
      <NuxtLink
        to="/"
        class="mb-[1.375rem] shrink-0 rounded-control dark:text-sun"
        aria-label="Investclaro, início"
      >
        <AppOwl class="size-[3.25rem]" />
      </NuxtLink>

      <nav
        aria-label="Principal"
        class="grid gap-1"
      >
        <AppNavLink
          v-for="item in MAIN_NAV"
          :key="item.to"
          :item="item"
          :label="item.label"
          :active="isNavActive(item, route.path)"
        />
      </nav>

      <AppNavLink
        class="mt-auto mb-1"
        :item="PROFILE_NAV"
        :label="firstName"
        :spoken="`${PROFILE_NAV.label}: ${firstName}`"
        :active="isNavActive(PROFILE_NAV, route.path)"
      />
    </div>
  </aside>
</template>
