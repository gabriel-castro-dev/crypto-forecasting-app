<script setup lang="ts">
/** Falha do envio, acima dos campos. Recebe o foco para ser lida na hora. */
const props = withDefaults(defineProps<{
  message: string | null
  hint?: string | null
}>(), { hint: null })

const box = useTemplateRef('box')
watch(() => props.message, async (message) => {
  if (!message) return
  await nextTick()
  box.value?.focus()
})
</script>

<template>
  <div
    v-if="props.message"
    ref="box"
    tabindex="-1"
    class="outline-none"
  >
    <AppNotice
      kind="error"
      :title="props.message"
      :description="props.hint ?? undefined"
    />
  </div>
</template>
