<script setup lang="ts">
const props = withDefaults(defineProps<{
  autocomplete?: 'current-password' | 'new-password'
}>(), { autocomplete: 'current-password' })

const model = defineModel<string>({ default: '' })
const visible = ref(false)
</script>

<template>
  <UInput
    v-model="model"
    :type="visible ? 'text' : 'password'"
    :autocomplete="props.autocomplete"
    class="w-full"
    :ui="{ base: 'pe-13', trailing: 'pe-0.5' }"
  >
    <template #trailing>
      <UButton
        color="neutral"
        variant="ghost"
        class="text-default"
        :icon="visible ? 'i-ph-eye-slash-bold' : 'i-ph-eye-bold'"
        aria-label="Mostrar senha"
        :aria-pressed="visible"
        @click="visible = !visible"
      />
    </template>
  </UInput>
</template>
