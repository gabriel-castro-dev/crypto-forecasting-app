<script setup lang="ts">
import { useDropZone, useFileDialog } from '@vueuse/core'

/** Escolher ou soltar os arquivos já envia. No celular não se fala em soltar. */
const props = defineProps<{ busy: boolean }>()
const emit = defineEmits<{ files: [files: File[]] }>()

const send = (files: FileList | File[] | null) => {
  if (files?.length && !props.busy) emit('files', [...files])
}
const zone = useTemplateRef<HTMLElement>('zone')
const { isOverDropZone } = useDropZone(zone, { onDrop: send })
const { open, onChange } = useFileDialog({
  accept: '.xlsx,.pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/pdf',
  multiple: true,
  reset: true,
})
onChange(send)
</script>

<template>
  <section
    ref="zone"
    class="grid justify-items-center gap-3 rounded-panel border-2 border-dashed border-strong px-6 py-11 text-center"
    :class="isOverDropZone ? 'bg-surface-2' : 'bg-surface'"
    :aria-busy="props.busy"
  >
    <UIcon
      name="i-ph-file-xls-bold"
      class="size-5"
      aria-hidden="true"
    />
    <h2 class="ic-h2">
      <span class="max-md:hidden">Solte aqui os arquivos da B3</span>
      <span class="md:hidden">Escolha o arquivo da B3</span>
    </h2>
    <p class="text-toned">
      Excel (.xlsx) de Movimentação ou de Posição. Pode enviar vários, de até 5 MB cada.
      Fundos de investimento não aparecem na B3: envie aqui o extrato de fundos do Inter, em PDF.
    </p>
    <UButton
      icon="i-ph-upload-simple-bold"
      :loading="props.busy"
      :label="props.busy ? 'Lendo os arquivos…' : 'Escolher arquivos'"
      @click="open()"
    />
    <p class="ic-meta max-w-[44ch]">
      Lemos o arquivo e descartamos em seguida. Ele nunca é guardado, nem o CPF e o número de conta que estão nele.
    </p>
  </section>
</template>
