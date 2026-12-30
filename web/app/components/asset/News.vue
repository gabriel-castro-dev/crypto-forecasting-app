<script setup lang="ts">
import type { Market } from '~/types/api'
import type { NewsItem } from '~/types/news'
import { noNewsSentence } from '~/utils/news'

/** "Notícias e documentos". Conteúdo de apoio: enquanto carrega, em 503 ou em erro, não aparece. */
const props = defineProps<{
  market: Market
  symbol: string
  /** O que "Por que mexeu?" já mostra. */
  alreadyShown: readonly NewsItem[]
}>()

const { first, items, hasMore, showMore, loadingMore, moreFailed } = useAssetNews(props.market, props.symbol, () => props.alreadyShown)

const page = computed(() => first.data.value)
/** Sem nenhuma coleta concluída, ainda não dá para dizer que não há notícia. */
const nothingFound = computed(() => !!page.value?.updated_at && !page.value.items.length && !props.alreadyShown.length)

const section = useTemplateRef<HTMLElement>('section')
useHashSection(section)

const list = useTemplateRef<HTMLUListElement>('list')
/** O foco vai para o primeiro item novo: o botão pode sumir. */
async function more() {
  const before = items.value.length
  await showMore()
  await nextTick()
  list.value?.children[before]?.querySelector('a')?.focus()
}
</script>

<template>
  <section
    v-if="items.length || nothingFound"
    id="noticias"
    ref="section"
    class="scroll-mt-20 outline-none md:scroll-mt-5"
    tabindex="-1"
    aria-labelledby="titulo-noticias"
  >
    <h2
      id="titulo-noticias"
      class="ic-h2 mb-3"
    >
      {{ props.alreadyShown.length ? 'Outras notícias e documentos' : 'Notícias e documentos' }}
    </h2>
    <div
      v-if="items.length"
      class="ic-panel"
    >
      <ul ref="list">
        <AssetNewsRow
          v-for="item in items"
          :key="item.id"
          :item="item"
        />
      </ul>
    </div>
    <p
      v-else
      class="text-toned"
    >
      {{ noNewsSentence(page?.sources ?? []) }}
    </p>
    <p
      v-if="moreFailed"
      class="mt-2 text-sm text-toned"
      role="alert"
    >
      Não conseguimos carregar mais. Tente de novo.
    </p>
    <div class="mt-2 flex flex-wrap items-center gap-x-4">
      <UButton
        v-if="hasMore"
        class="-ml-2.5"
        variant="ghost"
        label="Mostrar mais"
        aria-label="Mostrar mais notícias e documentos"
        :loading="loadingMore"
        @click="more"
      />
      <DataDate
        :class="items.length ? 'ml-auto' : ''"
        :updated-at="page?.updated_at"
      />
    </div>
  </section>
</template>
