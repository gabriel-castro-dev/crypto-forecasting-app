<script setup lang="ts">
const { hidden, toggle } = useHiddenValues()
</script>

<template>
  <UButton
    color="neutral"
    variant="ghost"
    :icon="hidden ? 'i-ph-eye-slash-bold' : 'i-ph-eye-bold'"
    aria-label="Ocultar valores"
    :aria-pressed="hidden"
    @click="toggle"
  />
</template>
