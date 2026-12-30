<script setup lang="ts">
import type { ImportPreview } from '~/types/portfolio'
import { classFill } from '~/utils/asset-class'
import { alreadyThere, countOf, importParts, leftOutReasons } from '~/utils/import-files'

/** Quadro ao lado da conferência: o que entra, o que já estava, o que ficou de fora e salvar. */
const props = defineProps<{ preview: ImportPreview }>()
defineSlots<{ default: () => unknown }>()

const LOOK = { exchange: 'stock', fixed_income: 'fixed_income', fund: 'fund' } as const
const parts = computed(() => importParts(props.preview))
const existing = computed(() => alreadyThere(props.preview))
const leftOut = computed(() => leftOutReasons(props.preview))
const rejected = computed(() => props.preview.files.flatMap(file => (file.rejected ?? []).map(row => ({ ...row, file: file.file_name }))))
const outside = computed(() => leftOut.value.reduce((sum, { count }) => sum + count, 0) + rejected.value.length)
</script>

<template>
  <aside class="ic-block p-5 md:px-[1.375rem]">
    <h2 class="ic-h2">
      O que entra na carteira
    </h2>
    <ul class="mt-3 grid gap-2">
      <li
        v-for="part in parts"
        :key="part.key"
        class="rounded-control px-3.5 py-2.5 leading-[1.4]"
        :class="classFill(LOOK[part.key])"
      >
        <b class="block text-[1.0625rem] font-semibold">{{ part.title }}</b>
        <span class="text-sm">{{ part.detail }}</span>
      </li>
    </ul>
    <p
      v-if="!parts.length"
      class="text-toned"
    >
      Nenhum lançamento novo.
    </p>
    <p
      v-if="existing"
      class="mt-3.5 leading-[1.45]"
    >
      {{ existing === 1 ? '1 lançamento já estava na carteira e não será repetido.' : `${existing} lançamentos já estavam na carteira e não serão repetidos.` }}
    </p>
    <details
      v-if="outside"
      class="mt-1"
    >
      <summary class="min-h-11 cursor-pointer content-center font-semibold">
        {{ outside === 1 ? '1 linha ficou de fora' : `${outside} linhas ficaram de fora` }}{{ rejected.length ? '' : ', sem mudar nada' }}
      </summary>
      <ul class="grid max-h-72 gap-1.5 overflow-y-auto pb-2 text-sm text-toned">
        <li
          v-for="item in leftOut"
          :key="item.reason"
        >
          {{ countOf(item.count, 'linha', 'linhas') }}: {{ item.reason }}.
        </li>
        <li
          v-for="row in rejected"
          :key="`${row.file}${row.row}`"
          class="wrap-anywhere"
        >
          Linha {{ row.row }} de {{ row.file }}: {{ row.reason }}.
        </li>
      </ul>
    </details>
    <div class="mt-4 grid gap-2">
      <slot />
    </div>
  </aside>
</template>
