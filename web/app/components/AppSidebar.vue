<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import { PROFILE_NAV, isNavActive, sidebarNav } from '~/utils/nav'

/** Barra lateral de 104 px, a partir de 768: amarela no claro, petróleo no escuro. */
const route = useRoute()
const { name } = useAccountIdentity()

const items = sidebarNav(ruleChanges.length)
const firstName = computed(() => name.value.split(/\s+/)[0] ?? name.value)
</script>

<template>
  <aside class="hidden w-[104px] shrink-0 bg-nav text-nav-text md:block">
    <div class="sticky top-0 flex h-dvh flex-col items-center overflow-y-auto py-5 [scrollbar-width:none]">
      <NuxtLink
        to="/"
        class="mb-[22px] shrink-0 rounded-control dark:text-sun"
        aria-label="Investclaro, início"
      >
        <AppOwl class="size-[52px]" />
      </NuxtLink>

      <nav
        aria-label="Principal"
        class="grid gap-1"
      >
        <AppNavLink
          v-for="item in items"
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
