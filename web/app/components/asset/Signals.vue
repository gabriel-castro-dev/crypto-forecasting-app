<script setup lang="ts">
import { signalView } from '~/utils/signals'

/** Fatos que se destacam no ativo. Sem nenhum, a seção some; sem a tabela no banco, a Faixa provável já avisa. */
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
  <section v-if="['ready', 'error'].includes(signals.phase.value)">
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
        <div class="ic-panel">
          <InfoRow
            v-for="(signal, i) in data"
            :key="i"
            :icon="signal.icon"
            :title="signal.title"
          >
            {{ signal.text }}
          </InfoRow>
        </div>
      </template>
    </DataState>
  </section>
</template>
