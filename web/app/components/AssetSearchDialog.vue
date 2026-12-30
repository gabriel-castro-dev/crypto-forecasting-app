<script setup lang="ts">
import { onKeyStroke } from '@vueuse/core'

/** Busca global: o botão do topo ou a tecla `/` abrem a mesma janela. */
defineOptions({ inheritAttrs: false })

const open = ref(false)

onKeyStroke('/', (event) => {
  if (event.ctrlKey || event.metaKey || event.altKey) return
  const target = event.target as HTMLElement
  if (target.isContentEditable || target.closest('input, textarea, select, [role="dialog"]')) return
  event.preventDefault()
  open.value = true
})
</script>

<template>
  <UModal
    v-model:open="open"
    title="Buscar ativo"
    description="Procura ações, FIIs, ETFs, BDRs e cripto."
    :ui="{ content: 'top-0 max-md:left-0 max-md:w-full max-md:max-w-none max-md:translate-x-0 translate-y-0 rounded-t-none md:top-5 md:rounded-panel', description: 'sr-only' }"
  >
    <UButton
      v-bind="$attrs"
      color="neutral"
      variant="outline"
      size="xl"
      icon="i-ph-magnifying-glass-bold"
      aria-label="Buscar ativo"
      aria-keyshortcuts="/"
    />
    <template #body>
      <AssetSearch
        autofocus
        class="w-full"
        @select="open = false"
      />
    </template>
  </UModal>
</template>
