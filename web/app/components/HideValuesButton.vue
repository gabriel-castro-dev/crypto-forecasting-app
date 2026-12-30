<script setup lang="ts">
const { hidden, toggle } = useHiddenValues()
</script>

<template>
  <UButton
    color="neutral"
    variant="ghost"
    :icon="hidden ? 'i-lucide-eye-off' : 'i-lucide-eye'"
    aria-label="Ocultar valores"
    :aria-pressed="hidden"
    @click="toggle"
  />
</template>
