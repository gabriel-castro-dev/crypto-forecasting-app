<script setup lang="ts">
import { useDropZone } from '@vueuse/core'

/** Escolher ou soltar os arquivos já lê. No celular não se fala em soltar. */
const props = defineProps<{ busy: boolean, hasFiles: boolean }>()
const emit = defineEmits<{ files: [files: File[]], choose: [] }>()

const zone = useTemplateRef<HTMLElement>('zone')
const { isOverDropZone } = useDropZone(zone, {
  onDrop: (files) => {
    if (files?.length && !props.busy) emit('files', files)
  },
})
</script>

<template>
  <section
    ref="zone"
    class="flex flex-wrap items-center justify-between gap-x-8 gap-y-4 rounded-panel border-2 border-dashed border-strong p-5 transition-colors duration-160 md:px-[1.875rem] md:py-7"
    :class="isOverDropZone ? 'bg-surface-2' : ''"
    :aria-busy="props.busy"
  >
    <div>
      <h2 class="ic-h2">
        <span class="max-md:hidden">Solte os arquivos aqui, todos juntos</span>
        <span class="md:hidden">Escolha os arquivos, todos juntos</span>
      </h2>
      <p class="mt-1.5 max-w-[60ch] text-toned">
        Juntos, eles se completam: um conta a história, outro diz quanto vale, outro traz os fundos. Você confere tudo antes de salvar.
      </p>
    </div>
    <UButton
      icon="i-ph-upload-simple-bold"
      :color="props.hasFiles ? 'neutral' : 'primary'"
      :variant="props.hasFiles ? 'outline' : 'solid'"
      :loading="props.busy"
      :label="props.busy ? 'Lendo os arquivos…' : props.hasFiles ? 'Escolher mais arquivos' : 'Escolher arquivos'"
      @click="emit('choose')"
    />
  </section>
</template>
