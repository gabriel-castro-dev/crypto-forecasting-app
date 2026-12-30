<script setup lang="ts">
import type { NewsItem } from '~/types/news'
import type { WealthClass } from '~/utils/asset-class'
import { safeUrl } from '~/utils/news'
import { headlineDate, headlineSource } from '~/utils/news-feed'

/**
 * Manchete inteira, jornal, dia e hora, em `<ul>`. A linha abre a matéria no site do jornal, em outra
 * aba. O título vem de fora: é sempre texto, nunca HTML.
 */
const props = withDefaults(defineProps<{
  item: NewsItem
  /** Código do papel ou a palavra do assunto. */
  code: string
  assetClass?: WealthClass | null
  /** "Pode mexer com PETR4." */
  effect?: string
}>(), { assetClass: null, effect: '' })

const source = computed(() => `${headlineSource(props.item)}, ${headlineDate(props.item)}`)
const url = computed(() => safeUrl(props.item.url))
</script>

<template>
  <TileRow
    :title="props.item.title"
    :code="props.code"
    :asset-class="props.assetClass"
    :href="url"
    :spoken="url ? `${props.item.title}, ${source}. ${props.effect} Abre em outra aba` : undefined"
  >
    <p class="text-sm">
      {{ props.effect ? `${source}. ${props.effect}` : source }}
    </p>
    <template
      v-if="url"
      #end
    >
      <UIcon
        name="i-ph-arrow-square-out-bold"
        class="size-5 align-middle text-toned"
        aria-hidden="true"
      />
    </template>
  </TileRow>
</template>
