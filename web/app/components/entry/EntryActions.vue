<script setup lang="ts">
/** Botões do fim do formulário: salvar ou, sem resposta do servidor, conferir. */
const props = defineProps<{ unsure: boolean, saving: boolean }>()
const emit = defineEmits<{ retry: [] }>()
</script>

<template>
  <div class="flex flex-wrap gap-3">
    <UButton
      v-if="props.unsure"
      :loading="props.saving"
      :label="props.saving ? 'Conferindo…' : 'Conferir'"
      @click="emit('retry')"
    />
    <UButton
      v-else
      type="submit"
      :loading="props.saving"
      :label="props.saving ? 'Salvando…' : 'Salvar'"
    />
    <UButton
      v-if="!props.unsure"
      to="/carteira"
      color="neutral"
      variant="outline"
      label="Cancelar"
    />
  </div>
</template>
