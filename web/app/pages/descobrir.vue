<script setup lang="ts">
/** Descobrir provisório: a busca nova e a tabela de cripto da v3 (Design.md, seção 8). */
useHead({ title: 'Descobrir' })
</script>

<template>
  <div>
    <ScreenHeader
      title="Descobrir"
      search
    />
    <LegacyMarket />
  </div>
</template>
