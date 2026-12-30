<script setup lang="ts">
import type { Move } from '~/types/news'
import { moveSentence } from '~/utils/news'

/** "Por que mexeu?": a variação forte e o que saiu perto dela. Nunca afirma causa. */
const props = defineProps<{ move: Move, code: string }>()

const section = useTemplateRef<HTMLElement>('section')
useHashSection(section)
</script>

<template>
  <section
    id="por-que-mexeu"
    ref="section"
    class="scroll-mt-20 outline-none md:scroll-mt-5"
    tabindex="-1"
    aria-labelledby="titulo-por-que-mexeu"
  >
    <h2
      id="titulo-por-que-mexeu"
      class="ic-h2 mb-3"
    >
      Por que mexeu?
    </h2>
    <div class="ic-panel">
      <div class="px-4 py-5 md:px-5">
        <p class="text-lg/snug font-semibold">
          {{ moveSentence(props.move, props.code) }}
        </p>
        <p class="mt-1.5 text-[0.9375rem] text-toned">
          {{ props.move.items.length
            ? 'Saíram perto dessa data. Isso não quer dizer que foram a causa.'
            : 'Não encontramos notícia nem documento perto dessa data.' }}
        </p>
      </div>
      <ul
        v-if="props.move.items.length"
        class="border-t border-line"
      >
        <AssetNewsRow
          v-for="item in props.move.items"
          :key="item.id"
          :item="item"
        />
      </ul>
    </div>
  </section>
</template>
