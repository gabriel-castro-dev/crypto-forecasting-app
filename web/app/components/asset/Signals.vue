<script setup lang="ts">
import { signalView } from '~/utils/signals'

/** Fatos que se destacam no ativo. Sem nenhum, a seção some. */
const props = defineProps<{ symbol: string }>()

const api = useApi()
const signals = useApiData(
  () => `asset-signals:b3:${props.symbol}`,
  async () => {
    const found = await api.get('/api/v1/assets/{market}/{symbol}/signals', { params: { path: { market: 'b3', symbol: props.symbol } } })
    const views = found.map(signal => signalView(signal)).filter(view => view !== null)
    return views.length ? views : null
  },
)
</script>

<template>
  <section v-if="signals.phase.value !== 'missing' && signals.phase.value !== 'loading'">
    <h2 class="ic-h2 mb-3">
      Sinais
    </h2>
    <DataState
      :source="signals"
      loading-label="Carregando os sinais…"
      error-title="Não conseguimos carregar os sinais"
      unavailable-title="Os sinais ainda não estão disponíveis"
    >
      <template #default="{ data }">
        <ul class="ic-panel">
          <FactRow
            v-for="(signal, i) in data"
            :key="i"
            v-bind="signal"
          />
        </ul>
      </template>
    </DataState>
  </section>
</template>
