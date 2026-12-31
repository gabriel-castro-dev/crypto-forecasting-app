<script setup lang="ts">
/** Falha de um bloco: o que falhou, que nada se perdeu e "Tentar de novo". */
const props = withDefaults(defineProps<{
  title: string
  description?: string
  /** Código para suporte, ex.: `GET /klines/1h · 503`. */
  detail?: string
  retryLabel?: string
  retrying?: boolean
  /** Ocupa a tela, à esquerda e sem bloco em volta. */
  page?: boolean
}>(), { page: false, description: '', detail: undefined, retryLabel: 'Tentar de novo', retrying: false })

const emit = defineEmits<{ retry: [] }>()
</script>

<template>
  <div
    class="flex flex-col"
    :class="props.page ? 'items-start gap-3 pt-10 md:pt-16' : 'ic-block min-h-[13.75rem] items-center justify-center gap-2.5 px-6 py-12 text-center'"
    role="alert"
  >
    <UIcon
      :name="props.page ? 'i-ph-warning-circle-bold' : 'i-ph-cloud-slash-bold'"
      :class="props.page ? 'size-[2.125rem] text-fall' : 'size-7'"
      aria-hidden="true"
    />
    <h2 :class="props.page ? 'text-[1.75rem] md:text-[2.1875rem]' : 'ic-h2'">
      {{ props.title }}
    </h2>
    <p
      v-if="props.description"
      :class="props.page ? 'ic-lead max-w-[60ch]' : 'max-w-[46ch] text-toned'"
    >
      {{ props.description }}
    </p>
    <UButton
      icon="i-ph-arrows-clockwise-bold"
      :label="props.retryLabel"
      :loading="props.retrying"
      @click="emit('retry')"
    />
    <span
      v-if="props.detail"
      class="ic-meta"
    >Código para suporte: {{ props.detail }}</span>
  </div>
</template>
