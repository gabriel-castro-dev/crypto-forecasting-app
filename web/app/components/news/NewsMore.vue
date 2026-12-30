<script setup lang="ts">
import type { PagedNews } from '~/composables/usePagedNews'

/** "Mostrar mais" de uma lista. O foco vai para o primeiro item novo: o botão pode sumir. */
const props = defineProps<{ news: PagedNews, list: HTMLElement | null }>()
const { hasMore, showMore, loadingMore, moreFailed } = props.news

async function more() {
  const before = props.list?.children.length ?? 0
  await showMore()
  await nextTick()
  props.list?.children[before]?.querySelector('a')?.focus()
}
</script>

<template>
  <div>
    <p
      v-if="moreFailed"
      class="mt-2 text-sm text-toned"
      role="alert"
    >
      Não conseguimos carregar mais. Tente de novo.
    </p>
    <UButton
      v-if="hasMore"
      class="mt-3"
      color="neutral"
      variant="outline"
      label="Mostrar mais"
      aria-label="Mostrar mais notícias"
      :loading="loadingMore"
      @click="more"
    />
  </div>
</template>
