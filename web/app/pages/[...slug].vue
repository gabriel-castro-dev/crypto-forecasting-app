<script setup lang="ts">
useHead({ title: 'Página não encontrada' })
</script>

<template>
  <div>
    <ScreenHeader
      title="Não encontramos esta página"
      search
    />
    <p class="mb-5 max-w-[60ch] text-toned">
      O endereço pode ter mudado. Busque um ativo ou volte para o começo.
    </p>
    <UButton
      to="/"
      label="Ir para o Início"
    />
  </div>
</template>
