<script setup lang="ts">
/** Ajuda `?` ao lado de um termo. Até duas frases (textos no Design.md, seção 10). */
const props = defineProps<{
  /** O termo explicado, para o leitor de tela. */
  term: string
  text: string
}>()
</script>

<template>
  <UPopover :ui="{ content: 'max-w-[280px] p-4 text-[0.9375rem]' }">
    <button
      type="button"
      class="relative -my-1 inline-grid size-7 place-items-center rounded-option align-middle text-dimmed after:absolute after:-inset-2 hover:text-default"
      :aria-label="`O que é ${props.term}`"
    >
      <UIcon
        name="i-lucide-circle-question-mark"
        class="size-4"
        aria-hidden="true"
      />
    </button>
    <template #content>
      <p>{{ props.text }}</p>
    </template>
  </UPopover>
</template>
