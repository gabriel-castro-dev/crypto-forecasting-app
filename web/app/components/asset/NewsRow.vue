<script setup lang="ts">
import type { NewsItem } from '~/types/news'
import { dayOf } from '~/utils/br-format'
import { newsLinkLabel, newsSource, safeUrl } from '~/utils/news'

/** Manchete inteira ou documento oficial, em `<ul>`. A linha toda é o link, em outra aba. */
const props = defineProps<{ item: NewsItem }>()

const url = computed(() => safeUrl(props.item.url))
</script>

<template>
  <TileRow
    :date="dayOf(props.item.published_at)"
    :title="props.item.title"
    :href="url"
    :spoken="newsLinkLabel(props.item)"
  >
    {{ newsSource(props.item) }}
  </TileRow>
</template>
