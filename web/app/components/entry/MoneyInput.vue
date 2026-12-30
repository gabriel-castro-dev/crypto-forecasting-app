<script setup lang="ts">
/** Campo de dinheiro, com R$ à esquerda e teclado de número. */
const props = defineProps<{ name: string, disabled?: boolean }>()
const model = defineModel<string>({ required: true })
</script>

<template>
  <UInput
    v-model="model"
    :name="props.name"
    inputmode="decimal"
    autocomplete="off"
    :disabled="props.disabled"
    class="w-full"
    :ui="{ leading: 'text-toned pointer-events-none', base: 'ps-11' }"
  >
    <template #leading>
      R$
    </template>
  </UInput>
</template>
