<script setup lang="ts">
useHead({ title: 'Página não encontrada' })
</script>

<template>
  <div>
    <!-- A busca está no meio da tela. -->
    <ScreenHeader
      title="Não encontramos esta página"
      :search="false"
    />
    <p class="mb-5 max-w-[60ch] text-toned">
      O endereço pode ter mudado. Busque um ativo ou volte para o começo.
    </p>
    <div class="mb-5 max-w-[560px]">
      <AssetSearch class="w-full" />
    </div>
    <UButton
      to="/"
      label="Ir para o Início"
    />
  </div>
</template>
