<script setup lang="ts">
/** Busca do celular: o ícone do topo abre a mesma busca em tela cheia. */
const open = ref(false)
</script>

<template>
  <UModal
    v-model:open="open"
    title="Buscar ativo"
    description="Procura ações, FIIs, ETFs, BDRs e cripto."
    :ui="{ content: 'top-0 left-0 w-full max-w-none translate-x-0 translate-y-0 rounded-t-none', description: 'sr-only' }"
  >
    <UButton
      color="neutral"
      variant="ghost"
      icon="i-lucide-search"
      aria-label="Buscar ativo"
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
