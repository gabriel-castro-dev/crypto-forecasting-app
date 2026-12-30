<script setup lang="ts">
import { useLocalStorage, useMediaQuery } from '@vueuse/core'
import { ruleChanges } from '#build/mudancas'
import { CHANGES_NAV, MAIN_NAV, PROFILE_NAV, isNavActive } from '~/utils/nav'

/** Barra lateral: 232 px, ou 72 px só com ícones (de 768 a 1099 px, ou recolhida pela pessoa). */
const route = useRoute()
const { name } = useAccountIdentity()
const { isDark, toggleTheme } = useTheme()

const collapsed = useLocalStorage<boolean>('ic:sidebar-collapsed', false)
const narrow = useMediaQuery('(max-width: 1099px)')
const compact = computed(() => narrow.value || collapsed.value)
const items = ruleChanges.length ? [...MAIN_NAV, CHANGES_NAV] : MAIN_NAV
const themeLabel = computed(() => (isDark.value ? 'Tema claro' : 'Tema escuro'))
</script>

<template>
  <aside
    class="hidden shrink-0 border-r border-line bg-nav md:block"
    :class="compact ? 'w-[72px]' : 'w-[232px]'"
  >
    <div
      class="sticky top-0 flex h-dvh flex-col gap-1 overflow-y-auto px-3 py-5"
    >
      <NuxtLink
        to="/"
        class="mb-5 self-start rounded-option"
        :class="compact ? 'mx-1.5' : 'mx-2'"
        aria-label="Investclaro, início"
      >
        <AppBrand
          :symbol="compact"
          class="h-9"
        />
      </NuxtLink>

      <nav
        aria-label="Principal"
        class="grid gap-1"
      >
        <AppSidebarItem
          v-for="item in items"
          :key="item.to"
          :to="item.to"
          :icon="item.icon"
          :label="item.label"
          :active="isNavActive(item, route.path)"
          :compact="compact"
        />
      </nav>

      <div class="mt-auto grid gap-1 border-t border-line pt-3">
        <AppSidebarItem
          v-if="!narrow"
          :icon="collapsed ? 'i-lucide-panel-left-open' : 'i-lucide-panel-left-close'"
          :label="collapsed ? 'Abrir menu' : 'Recolher menu'"
          :compact="compact"
          @click="collapsed = !collapsed"
        />
        <AppSidebarItem
          :icon="isDark ? 'i-lucide-sun' : 'i-lucide-moon'"
          :label="themeLabel"
          :compact="compact"
          @click="toggleTheme()"
        />
        <AppSidebarItem
          :to="PROFILE_NAV.to"
          :icon="PROFILE_NAV.icon"
          :label="name"
          :hint="PROFILE_NAV.label"
          :active="isNavActive(PROFILE_NAV, route.path)"
          :compact="compact"
        />
      </div>
    </div>
  </aside>
</template>
