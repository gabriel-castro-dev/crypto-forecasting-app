<script setup lang="ts">
import { useClipboard } from '@vueuse/core'

/** Linha do que digitar na corretora. Com `copy`, tem o botão de copiar. */
const props = withDefaults(defineProps<{ label: string, value: string, copy?: string, of?: string }>(), { copy: undefined, of: '' })

const { copy: write, copied } = useClipboard({ legacy: true, copiedDuring: 2500 })
const failed = ref(false)
async function run() {
  failed.value = false
  try {
    await write(props.copy ?? '')
  } catch {
    failed.value = true
  }
}
</script>

<template>
  <div class="grid min-h-14 grid-cols-[minmax(0,1fr)_auto_2.75rem] items-center gap-3 border-t border-line py-1 pr-2 pl-[1.375rem] first:border-t-0">
    <span class="text-toned">{{ props.label }}</span>
    <b
      class="num text-right font-semibold"
      translate="no"
    >{{ props.value }}</b>
    <UButton
      v-if="props.copy"
      color="neutral"
      variant="ghost"
      :icon="copied ? 'i-ph-check-bold' : 'i-ph-copy-bold'"
      :aria-label="`Copiar ${props.label.toLowerCase()}${props.of}`"
      @click="run"
    />
    <p
      class="ic-meta col-span-full -mt-1 text-right empty:hidden"
      role="status"
    >
      {{ copied ? 'Copiado' : failed ? 'Não deu para copiar. Selecione o texto.' : '' }}
    </p>
  </div>
</template>
