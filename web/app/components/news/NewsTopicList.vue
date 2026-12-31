<script setup lang="ts">
import type { NewsContext } from '~/composables/useMarketNews'
import type { PagedNews } from '~/composables/usePagedNews'

/** Um assunto inteiro, de 10 em 10. */
const props = defineProps<{
  title: string
  news: PagedNews
  by: 'paper' | 'subject'
  context: NewsContext
}>()

const { first, items } = props.news
const box = useTemplateRef<HTMLElement>('box')
const list = computed(() => (items.value.length ? box.value?.querySelector('ul') ?? null : null))
</script>

<template>
  <section class="grid max-w-[53.75rem] gap-4 big:max-w-none">
    <NewsFeedNote
      warning
      :updated-at="first.data.value?.updated_at"
    />
    <h2 class="ic-h2">
      {{ props.title }}
    </h2>
    <DataState
      :source="first"
      loading-label="Carregando as notícias…"
      error-title="Não conseguimos carregar as notícias"
      unavailable-title="Notícias ainda não estão disponíveis"
    >
      <template #skeleton>
        <NewsSkeleton :rows="6" />
      </template>
      <template #missing>
        <slot name="missing" />
      </template>
      <div
        ref="box"
        class="-mt-2.5"
      >
        <NewsHeadlines
          v-if="items.length"
          big-columns
          :items="items"
          :by="props.by"
          :context="props.context"
        />
        <p
          v-else
          class="mt-2.5 text-toned"
        >
          Nada novo sobre este assunto nos últimos 7 dias.
        </p>
        <NewsMore
          :news="props.news"
          :list="list"
        />
      </div>
      <NewsFeedNote
        class="mt-6"
        :updated-at="first.data.value?.updated_at"
      />
    </DataState>
  </section>
</template>
