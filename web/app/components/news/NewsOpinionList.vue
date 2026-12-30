<script setup lang="ts">
import type { NewsItem } from '~/types/news'
import { safeUrl } from '~/utils/news'
import { headlineDate } from '~/utils/news-feed'

/** O que os analistas dizem: o jornal vem antes da manchete, e o aviso de que é opinião, antes de tudo. */
const props = withDefaults(defineProps<{
  items: readonly NewsItem[]
  /** No celular aparecem só as primeiras. */
  mobileCount?: number
}>(), { mobileCount: Infinity })

const list = useTemplateRef<HTMLUListElement>('list')
defineExpose({ list })

const rows = computed(() => props.items.map((item) => {
  const url = safeUrl(item.url)
  const source = `${item.source_name}, ${headlineDate(item, { time: false })}`
  return { item, url, source, link: url ? { 'href': url, 'target': '_blank', 'rel': 'noopener noreferrer', 'aria-label': `${source}: ${item.title}. Abre em outra aba` } : {} }
}))
</script>

<template>
  <section
    class="rounded-panel bg-surface-2 px-5 pt-5 pb-2 max-md:-mx-1 md:px-6 md:pt-[1.375rem] md:pb-2.5"
    aria-labelledby="analistas"
  >
    <h2
      id="analistas"
      class="ic-h2"
    >
      O que dizem os analistas
    </h2>
    <p class="mt-1 text-pretty text-toned">
      É a opinião deles, publicada pelos jornais. Não é recomendação do Investclaro.
    </p>
    <ul
      ref="list"
      class="mt-2"
    >
      <li
        v-for="({ item, url, source, link }, i) in rows"
        :key="item.id"
        class="border-t border-line first:border-t-0"
        :class="i >= props.mobileCount ? 'max-md:hidden' : ''"
      >
        <component
          :is="url ? 'a' : 'div'"
          v-bind="link"
          class="group grid grid-cols-[minmax(0,1fr)_1.25rem] items-center gap-x-3.5 rounded-option py-3"
        >
          <span class="min-w-0 wrap-anywhere">
            <span class="block text-sm text-toned">{{ source }}</span>
            <span
              class="block text-[1.1875rem] leading-[1.25] font-semibold underline-offset-3"
              :class="url ? 'group-hover:underline' : ''"
            >{{ item.title }}</span>
          </span>
          <UIcon
            v-if="url"
            name="i-ph-arrow-square-out-bold"
            class="size-5 text-toned"
            aria-hidden="true"
          />
        </component>
      </li>
    </ul>
  </section>
</template>
