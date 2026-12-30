<script setup lang="ts">
import { countOf } from '~/utils/import-files'

/** "Seus títulos seguem a regra antiga", no detalhe de um aviso: a pessoa tem o tipo, mas de antes da regra. */
const props = defineProps<{ papers: readonly string[] }>()

/** `LCI Banco Litoral (2 títulos)`: nomes iguais contam juntos. */
const names = computed(() => new Intl.ListFormat('pt-BR').format([...new Set(props.papers)].map((name) => {
  const count = props.papers.filter(paper => paper === name).length
  return count > 1 ? `${name} (${countOf(count, 'título', 'títulos')})` : name
})))
</script>

<template>
  <section class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 ic-block p-4">
    <UIcon
      name="i-ph-check-circle-bold"
      class="size-[1.375rem]"
      aria-hidden="true"
    />
    <div>
      <h2 class="ic-h3">
        O que você já tem não muda
      </h2>
      <p class="mt-1 text-toned">
        {{ names }}: {{ props.papers.length > 1 ? 'emitidos' : 'emitido' }} antes desta regra. Ela vale para títulos novos.
      </p>
    </div>
  </section>
</template>
