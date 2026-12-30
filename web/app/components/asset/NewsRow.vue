<script setup lang="ts">
import type { NewsItem } from '~/types/news'
import { newsDate, newsLinkLabel, safeUrl } from '~/utils/news'

/** Manchete inteira ou documento oficial, em `ul` dentro de `ic-panel`. A linha toda é o link, em outra aba. */
const props = defineProps<{ item: NewsItem }>()

const url = computed(() => safeUrl(props.item.url))
</script>

<template>
  <li class="group border-t border-line first:border-t-0">
    <component
      :is="url ? 'a' : 'div'"
      :href="url"
      :target="url ? '_blank' : undefined"
      :rel="url ? 'noopener noreferrer' : undefined"
      :aria-label="url ? newsLinkLabel(props.item) : undefined"
      class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3.5 px-4 py-3.5 -outline-offset-2! group-last:rounded-b-[13px] md:px-5"
      :class="url ? 'hover:bg-surface-2' : ''"
    >
      <span class="min-w-0 wrap-anywhere">
        <span class="block font-semibold">{{ props.item.title }}</span>
        <span class="block text-sm text-toned">
          <template v-if="props.item.kind === 'filing'">
            <UIcon
              name="i-ph-file-text-bold"
              class="mr-1 size-4 align-[-3px] text-default"
              aria-hidden="true"
            /><span class="font-semibold text-default">Documento oficial</span> ·
          </template>
          {{ props.item.source_name }} · {{ newsDate(props.item) }}
        </span>
      </span>
      <UIcon
        v-if="url"
        name="i-ph-arrow-square-out-bold"
        class="size-4 text-toned"
        aria-hidden="true"
      />
    </component>
  </li>
</template>
