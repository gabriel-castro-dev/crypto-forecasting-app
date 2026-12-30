<script setup lang="ts">
import type { Notice } from '~/utils/notifications'

/** O que o sino abre: para ver agora, novidades da carteira e jornais (Design.md, seção 6). */
const emit = defineEmits<{ close: [] }>()

const { source, groups, unreadCount, markRead, markAllRead } = useNotifications()
const sections = computed(() => [
  { title: 'Para ver agora', look: 'short' as const, items: groups.value.now },
  { title: 'Novidades da sua carteira', look: 'full' as const, items: groups.value.portfolio },
  { title: 'Nos jornais', look: 'full' as const, items: groups.value.press },
].filter(section => section.items.length))

function open(notice: Notice) {
  void markRead([notice.key])
  // Jornal abre em outra aba: o painel continua onde estava.
  if (notice.target.screen !== 'external') emit('close')
}
</script>

<template>
  <div>
    <header class="flex min-h-7 items-center justify-between gap-3 px-2.5">
      <h2 class="ic-h2">
        Avisos
      </h2>
      <button
        v-if="unreadCount"
        type="button"
        class="relative rounded-option text-sm font-semibold underline underline-offset-3 after:absolute after:-inset-x-2 after:-inset-y-3"
        @click="markAllRead()"
      >
        Marcar todos como lidos
      </button>
    </header>

    <DataState
      :source="source"
      loading-label="Carregando seus avisos…"
      error-title="Não conseguimos carregar seus avisos"
      unavailable-title="Avisos ainda não disponíveis"
    >
      <template #skeleton>
        <div class="grid gap-3 px-2.5 pt-4 pb-2">
          <USkeleton
            v-for="i in 4"
            :key="i"
            class="h-[52px] w-full"
          />
        </div>
      </template>
      <template #unavailable>
        <p class="px-2.5 pt-3 pb-2 text-toned">
          Avisos ainda não disponíveis.
        </p>
      </template>
      <p
        v-if="!sections.length"
        class="px-2.5 pt-3 pb-2 text-toned"
      >
        Nenhum aviso. Proventos, vencimentos e notícias da sua carteira aparecem aqui.
      </p>
      <section
        v-for="section in sections"
        :key="section.title"
      >
        <p
          :id="`avisos-${section.look}-${section.title.length}`"
          class="px-2.5 pt-3 pb-1.5 text-sm leading-[1.2] font-semibold text-toned"
        >
          {{ section.title }}
        </p>
        <ul
          class="grid gap-1"
          :aria-labelledby="`avisos-${section.look}-${section.title.length}`"
        >
          <NoticeItem
            v-for="notice in section.items"
            :key="notice.key"
            :notice="notice"
            :look="section.look"
            @open="open(notice)"
          />
        </ul>
      </section>
    </DataState>
  </div>
</template>
