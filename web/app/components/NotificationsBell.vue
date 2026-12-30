<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'

/** Sino do topo: painel no computador, folha no celular. O contador soma os não lidos. */
const { unreadCount } = useNotifications()
const open = ref(false)
const isMobile = useMediaQuery('(max-width: 767px)')
/** 10 px abaixo do sino, contando a seta. O nome é do painel, que o leitor de tela anuncia. */
const content = { 'align': 'end', 'sideOffset': 1, 'collisionPadding': 16, 'aria-label': 'Avisos' } as const
</script>

<template>
  <UDrawer
    v-if="isMobile"
    v-model:open="open"
    title="Avisos"
    description="O que mudou na sua carteira."
    :ui="{ header: 'sr-only', body: '-mx-3', container: 'max-h-[85dvh] overflow-y-auto pb-6' }"
  >
    <NotificationsBellButton
      :unread="unreadCount"
      :open="open"
    />
    <template #body>
      <NotificationsPanel @close="open = false" />
    </template>
  </UDrawer>
  <UPopover
    v-else
    v-model:open="open"
    :content="content"
    :arrow="{ width: 18, height: 9 }"
    :ui="{ content: 'w-[30.5rem] max-w-[calc(100vw-2rem)]', arrow: 'fill-(--ic-surface) stroke-0' }"
  >
    <NotificationsBellButton
      :unread="unreadCount"
      :open="open"
    />
    <template #content>
      <div class="max-h-[calc(100dvh-6rem)] overflow-y-auto rounded-panel px-3.5 pt-[1.125rem] pb-3">
        <NotificationsPanel @close="open = false" />
      </div>
    </template>
  </UPopover>
</template>
