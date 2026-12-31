<script setup lang="ts">
/** Assunto Analistas: só manchetes atribuídas ao jornal, com o aviso de que é opinião deles. */
const news = useTopicNews(['analysts'])
const { first, items } = news
const opinions = useTemplateRef<{ list: HTMLElement | null }>('opinions')
</script>

<template>
  <div class="grid max-w-[53.75rem] big:max-w-[72rem] gap-4">
    <NewsFeedNote
      warning
      :updated-at="first.data.value?.updated_at"
    />
    <DataState
      :source="first"
      loading-label="Carregando as notícias…"
      error-title="Não conseguimos carregar as notícias"
      unavailable-title="Notícias ainda não estão disponíveis"
    >
      <template #skeleton>
        <NewsSkeleton :rows="6" />
      </template>
      <NewsOpinionList
        v-if="items.length"
        ref="opinions"
        :items="items"
      />
      <p
        v-else
        class="text-toned"
      >
        Nada novo sobre este assunto nos últimos 7 dias.
      </p>
      <NewsMore
        :news="news"
        :list="opinions?.list ?? null"
      />
      <NewsFeedNote
        class="mt-6"
        :updated-at="first.data.value?.updated_at"
      />
    </DataState>
  </div>
</template>
