<script setup lang="ts">
import type { NewsContext } from '~/composables/useMarketNews'
import type { NewsItem } from '~/types/news'
import { newsTopicRoute } from '~/utils/news-topics'

/** "Economia e mundo" em Tudo. Sem o bloco da carteira ao lado, ocupa o lugar dele, em uma coluna. */
const props = defineProps<{
  items: readonly NewsItem[]
  loading: boolean
  context: NewsContext
  mobileCount: number
  columns?: boolean
}>()
</script>

<template>
  <section
    v-if="props.loading || props.items.length"
    aria-labelledby="economia"
    :aria-busy="props.loading"
  >
    <h2
      id="economia"
      class="ic-h2"
    >
      Economia e mundo
    </h2>
    <div
      v-if="props.loading"
      role="status"
    >
      <span class="sr-only">Carregando economia e mundo…</span>
      <NewsSkeleton
        aria-hidden="true"
        :rows="3"
      />
    </div>
    <template v-else>
      <NewsHeadlines
        class="mt-1.5"
        by="subject"
        :items="props.items"
        :context="props.context"
        :columns="props.columns"
        :mobile-count="props.mobileCount"
      />
      <NuxtLink
        :to="newsTopicRoute('economia')"
        class="ic-link mt-0.5 inline-flex min-h-11 items-center"
      >Ver mais de economia e mundo</NuxtLink>
    </template>
  </section>
</template>
