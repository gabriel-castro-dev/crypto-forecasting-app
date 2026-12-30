<script setup lang="ts">
import type { NewsContext } from '~/composables/useMarketNews'
import type { NewsItem } from '~/types/news'
import { headlineWord } from '~/utils/news-feed'

/** Lista de manchetes. `by`: o quadradinho traz o papel citado ou a palavra do assunto. */
const props = withDefaults(defineProps<{
  items: readonly NewsItem[]
  by: 'paper' | 'subject'
  context: NewsContext
  /** Duas colunas quando a lista ocupa a tela toda. */
  columns?: boolean
  /** Duas colunas só em monitor grande. */
  bigColumns?: boolean
  /** No celular aparecem só as primeiras. */
  mobileCount?: number
}>(), { columns: false, bigColumns: false, mobileCount: Infinity })

const { classes, effects } = props.context
const rows = computed(() => props.items.map((item) => {
  const [symbol] = item.symbols ?? []
  if (props.by === 'paper' && symbol) return { item, code: symbol, assetClass: classes.value.get(symbol) ?? null, effect: '' }
  // Só tem cor o assunto que costuma mexer com algo que a pessoa tem.
  const effect = item.label ? effects.value.get(item.label.id) : undefined
  return { item, code: headlineWord(item), assetClass: effect?.assetClass ?? null, effect: effect?.text ?? '' }
}))
</script>

<template>
  <ul :class="props.columns ? 'grid wide:grid-cols-2 wide:gap-x-9 desk:gap-x-14' : props.bigColumns ? 'grid grid-cols-[minmax(0,1fr)] big:grid-cols-2 big:gap-x-14 big:*:nth-2:border-t-0' : ''">
    <NewsHeadline
      v-for="(row, i) in rows"
      :key="row.item.id"
      v-bind="row"
      :class="[
        i >= props.mobileCount ? 'max-md:hidden' : '',
        props.columns ? 'wide:nth-2:border-t-0' : '',
      ]"
    />
  </ul>
</template>
