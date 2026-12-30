<script setup lang="ts">
import { messageOf } from '~/utils/api-errors'
import { countOf } from '~/utils/import-files'
import { nextStep } from '~/utils/next-step'
import { SPLITS_SETTLED_KEY } from '~/utils/splits'

/** Carteira: o que tenho e como vai? O valor fica sempre no topo; cada aba carrega sozinha. */
useHead({ title: 'Carteira' })

const TABS = [
  { key: 'posicoes', label: 'O que tenho' },
  { key: 'desempenho', label: 'Desempenho' },
  { key: 'proventos', label: 'Proventos' },
  { key: 'risco', label: 'Risco' },
] as const

const route = useRoute()
const tab = computed(() => TABS.find(item => item.key === (route.query.aba === 'raio-x' ? 'risco' : route.query.aba))?.key ?? 'posicoes')
const tabs = computed(() => [
  ...TABS.map(item => ({
    label: item.label,
    to: { path: '/carteira', query: item.key === 'posicoes' ? {} : { aba: item.key } },
    active: item.key === tab.value,
  })),
  { label: 'Vendas e imposto', to: '/carteira/imposto', active: false },
])

const portfolio = usePortfolioSummary()
const summary = computed(() => portfolio.data.value?.summary ?? null)
const live = useLivePortfolio(summary)
const doubtful = computed(() => portfolio.copy.value !== null && !summary.value)
const { items: splitsSettled } = useDeviceList(SPLITS_SETTLED_KEY)
/** Aqui só o que se resolve na própria carteira; ordens e lembretes ficam no Início. */
const step = computed(() => {
  // Sem tirar o lembrete de vendas da fila, ele esconderia o que se resolve aqui.
  const found = nextStep({ summary: summary.value, salesResolved: summary.value?.open_issues.sales_deadline?.month, splitsSettled: splitsSettled.value })
  return found?.kind === 'unrecognized' || found?.kind === 'split' || found?.kind === 'difference' ? found : null
})

const lastImport = useLastImport()
onBeforeRouteLeave(() => {
  lastImport.value = null
})

const api = useApi()
const portfolioChanged = usePortfolioChanged()
const undoing = ref(false)
const undone = ref(false)
const undoError = ref<string | null>(null)

const importedText = computed(() => {
  if (!lastImport.value) return ''
  const { imported } = lastImport.value
  const held = summary.value && !portfolio.updating.value ? ` Você tem ${countOf(summary.value.positions.length, 'ativo', 'ativos')}.` : ''
  if (!imported) return `As quantidades foram comparadas com as da B3.${held}`
  return `${countOf(imported, 'lançamento importado', 'lançamentos importados')}.${held}`
})

async function undo() {
  const done = lastImport.value
  if (!done?.batchId) return
  undoing.value = true
  undoError.value = null
  try {
    await api.delete('/api/v1/portfolios/{portfolio_id}/imports/{batch_id}', {
      params: { path: { portfolio_id: done.portfolioId, batch_id: done.batchId } },
    })
    lastImport.value = null
    undone.value = true
    await portfolioChanged()
  } catch (error) {
    undoError.value = messageOf(error)
  } finally {
    undoing.value = false
  }
}
</script>

<template>
  <div>
    <ScreenHeader
      title="Carteira"
      portfolio
    >
      <template #actions>
        <PortfolioAddMenu v-if="summary" />
      </template>
    </ScreenHeader>

    <AppNotice
      v-if="undoError"
      class="mb-6"
      kind="error"
      title="Não conseguimos desfazer a importação"
      :description="undoError"
    />
    <AppNotice
      v-if="lastImport"
      class="mb-6"
      kind="done"
      title="Carteira atualizada"
      :description="importedText"
    >
      <template
        v-if="lastImport.batchId"
        #actions
      >
        <UButton
          variant="ghost"
          class="-ml-2.5"
          :loading="undoing"
          :label="undoing ? 'Desfazendo…' : 'Desfazer importação'"
          @click="undo"
        />
      </template>
    </AppNotice>
    <AppNotice
      v-else-if="undone"
      class="mb-6"
      kind="done"
      title="Importação desfeita"
      description="Sua carteira voltou ao que era antes do arquivo."
    />

    <DataState
      :source="portfolio"
      loading-label="Carregando sua carteira…"
      error-title="Não conseguimos carregar sua carteira"
      unavailable-title="Sua carteira ainda não está disponível"
    >
      <template #skeleton>
        <PortfolioHomeSkeleton />
      </template>
      <template #unavailable>
        <PortfolioUnavailable />
      </template>
      <template #default>
        <PortfolioHomeSkeleton v-if="doubtful" />
        <PortfolioInvite
          v-else-if="!summary"
          heading-level="h2"
        />
        <template v-else>
          <PortfolioValue
            class="mb-5"
            label="Valor total"
            :summary="live.summary.value ?? summary"
            :live-note="live.note.value"
            :source="portfolio"
          />
          <PortfolioNextStep
            v-if="step"
            class="mb-5"
            :step="step"
          />
          <LinkTabs
            label="Partes da carteira"
            :items="tabs"
          />
          <PortfolioPositions
            v-if="tab === 'posicoes'"
            :summary="live.summary.value ?? summary"
          />
          <PortfolioPerformance v-else-if="tab === 'desempenho'" />
          <PortfolioIncome v-else-if="tab === 'proventos'" />
          <PortfolioRisk
            v-else
            :summary="summary"
          />
        </template>
      </template>
    </DataState>
  </div>
</template>
