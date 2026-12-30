<script setup lang="ts">
/** Falha de um bloco: o que falhou, que nada se perdeu e "Tentar de novo". */
const props = withDefaults(defineProps<{
  title: string
  description?: string
  /** Código para suporte, ex.: `GET /klines/1h · 503`. */
  detail?: string
  retryLabel?: string
  retrying?: boolean
}>(), { description: '', detail: undefined, retryLabel: 'Tentar de novo', retrying: false })

const emit = defineEmits<{ retry: [] }>()
</script>

<template>
  <div
    class="ic-block flex min-h-[220px] flex-col items-center justify-center gap-2.5 px-6 py-12 text-center"
    role="alert"
  >
    <UIcon
      name="i-ph-cloud-slash-bold"
      class="size-7"
      aria-hidden="true"
    />
    <h2 class="ic-h2">
      {{ props.title }}
    </h2>
    <p
      v-if="props.description"
      class="max-w-[46ch] text-toned"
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
