<script setup lang="ts">
/** Realce curto quando o preço muda. Com "reduzir movimento" no aparelho, só o número troca. */
const props = defineProps<{ value: number | null | undefined }>()

const changes = ref(0)
watch(() => props.value, (now, before) => {
  if (now != null && before != null) changes.value += 1
})
</script>

<template>
  <!-- A chave recria o elemento para a animação recomeçar a cada mudança. -->
  <span
    :key="changes"
    :class="{ 'ic-flash': changes > 0 }"
  ><slot /></span>
</template>
