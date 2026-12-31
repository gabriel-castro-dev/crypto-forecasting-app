<script setup lang="ts">
import type { Paper } from '~/types/portfolio'
import { countOf } from '~/utils/import-files'

/** Depois de salvar: o que entrou, as taxas que o app calculou e as que faltam. */
const props = defineProps<{ papers: readonly Paper[] }>()
const lastImport = useLastImport()
const { undo, undoing, undone, problem } = useUndoImport()

const text = computed(() => (lastImport.value?.imported
  ? `${countOf(lastImport.value.imported, 'lançamento importado', 'lançamentos importados')}`
  : 'Valores e vencimentos guardados'))
</script>

<template>
  <div class="grid max-w-[51.25rem] grid-cols-[minmax(0,1fr)] gap-8">
    <AppNotice
      v-if="undone"
      kind="done"
      title="Envio desfeito"
      description="Sua carteira voltou ao que era antes dos arquivos."
    >
      <template #actions>
        <UButton
          to="/carteira"
          label="Ver carteira"
        />
      </template>
    </AppNotice>
    <template v-else>
      <AppNotice
        v-if="problem"
        kind="error"
        title="Não conseguimos desfazer o envio"
        :description="problem"
      />
      <AppNotice
        kind="done"
        :title="text"
        :description="props.papers.length ? 'Confira as taxas abaixo. Dá para fazer isso depois, na ficha de cada papel.' : undefined"
      >
        <template #actions>
          <UButton
            to="/carteira"
            label="Ver carteira"
          />
          <UButton
            v-if="lastImport?.batchId"
            variant="ghost"
            :loading="undoing"
            :label="undoing ? 'Desfazendo…' : 'Desfazer envio'"
            @click="undo"
          />
        </template>
      </AppNotice>
      <PaperRates :papers="props.papers" />
    </template>
  </div>
</template>
