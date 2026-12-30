<script setup lang="ts">
import type { ImportPaperLine } from '~/types/portfolio'
import { formatDay } from '~/utils/br-format'
import { PAPER_MOVEMENT_LABELS } from '~/utils/import-files'

/** Renda fixa que vai entrar, do mais novo para o mais antigo. Começa com 5 linhas. */
const props = defineProps<{ lines: ImportPaperLine[] }>()
const START = 5
const all = ref(false)
const shown = computed(() => (all.value ? props.lines : props.lines.slice(0, START)))
</script>

<template>
  <div>
    <ul class="ic-panel">
      <li
        v-for="(line, i) in shown"
        :key="i"
        class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 border-t border-line px-4 py-3 first:border-t-0 md:px-5"
      >
        <span class="min-w-0">
          <span class="block font-semibold wrap-anywhere">{{ PAPER_MOVEMENT_LABELS[line.kind] }} · {{ line.name }}</span>
          <span class="text-sm text-toned">{{ formatDay(line.movement_date) }} · <span translate="no">{{ line.code }}</span></span>
        </span>
        <span class="num text-right text-[0.9375rem]">
          <MoneyValue
            v-if="line.amount != null"
            :value="line.amount"
          />
          <template v-else>Valor aplicado não informado</template>
        </span>
      </li>
    </ul>
    <UButton
      v-if="props.lines.length > START"
      variant="ghost"
      class="mt-1 -ml-2.5"
      :aria-expanded="all"
      :label="all ? 'Mostrar menos' : `Mostrar os ${props.lines.length}`"
      @click="all = !all"
    />
  </div>
</template>
