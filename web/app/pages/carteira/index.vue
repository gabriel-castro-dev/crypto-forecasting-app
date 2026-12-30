<script setup lang="ts">
import { countOf } from '~/utils/import-files'

/** Carteira: o que eu tenho e quanto vale cada parte? O total fica no topo; cada aba carrega sozinha. */
useHead({ title: 'Carteira' })

const TABS = [
  { key: 'posicoes', label: 'O que tenho' },
  { key: 'desempenho', label: 'Desempenho' },
  { key: 'proventos', label: 'Proventos' },
  { key: 'risco', label: 'Risco' },
  { key: 'imposto', label: 'Vendas e imposto' },
] as const

const route = useRoute()
const tab = computed(() => TABS.find(item => item.key === (route.query.aba === 'raio-x' ? 'risco' : route.query.aba))?.key ?? 'posicoes')
const tabs = computed(() => TABS.map(item => ({
  label: item.label,
  to: { path: '/carteira', query: item.key === 'posicoes' ? {} : { aba: item.key } },
  active: item.key === tab.value,
})))

const holdings = useHoldings()
const { source, rows, groups, summary, isEmpty } = holdings

/** Papel com a ficha aberta. Pode vir no endereço: `/carteira?papel=ITUB4`. */
const opened = ref(typeof route.query.papel === 'string' ? route.query.papel : null)
watch(() => route.query.papel, (key) => {
  if (typeof key === 'string') opened.value = key
})
watch(tab, () => {
  opened.value = null
})
async function openFromNotice(key: string) {
  if (tab.value !== 'posicoes') await navigateTo('/carteira')
  opened.value = key
}

const lastImport = useLastImport()
onBeforeRouteLeave(() => {
  lastImport.value = null
})
const { undo, undoing, undone, problem: undoError } = useUndoImport()

const importedText = computed(() => {
  if (!lastImport.value) return ''
  const { imported } = lastImport.value
  const held = source.updating.value ? '' : ` Você tem ${countOf(rows.value.length, 'papel', 'papéis')}.`
  return `${imported ? `${countOf(imported, 'lançamento importado', 'lançamentos importados')}.` : 'Valores e quantidades conferidos com os arquivos.'}${held}`
})
</script>

<template>
  <div>
    <ScreenHeader
      title="Carteira"
      portfolio
      class="mb-2! md:mb-1.5!"
    >
      <template #actions>
        <template v-if="source.phase.value === 'ready' && !isEmpty">
          <UButton
            v-if="tab === 'posicoes'"
            to="/carteira/importar"
            color="neutral"
            variant="outline"
            label="Enviar arquivos"
            class="max-md:hidden"
          />
          <PortfolioAddMenu />
        </template>
      </template>
    </ScreenHeader>

    <AppNotice
      v-if="undoError"
      class="mb-5"
      kind="error"
      title="Não conseguimos desfazer o envio"
      :description="undoError"
    />
    <AppNotice
      v-if="lastImport"
      class="mb-5"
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
          :label="undoing ? 'Desfazendo…' : 'Desfazer envio'"
          @click="undo"
        />
      </template>
    </AppNotice>
    <AppNotice
      v-else-if="undone"
      class="mb-5"
      kind="done"
      title="Envio desfeito"
      description="Sua carteira voltou ao que era antes dos arquivos."
    />

    <DataState
      :source="source"
      loading-label="Carregando sua carteira…"
      error-title="Não conseguimos carregar sua carteira"
      unavailable-title="Sua carteira ainda não está disponível"
    >
      <template #skeleton>
        <HoldingsSkeleton />
      </template>
      <template #unavailable>
        <PortfolioUnavailable />
      </template>
      <template #default>
        <PortfolioInvite
          v-if="isEmpty"
          heading-level="h2"
        />
        <template v-else>
          <HoldingsTotal
            v-if="rows.length"
            :holdings="holdings"
          />
          <HoldingsNotices
            :holdings="holdings"
            @open="openFromNotice"
          />
          <LinkTabs
            label="Partes da carteira"
            :items="tabs"
          />
          <template v-if="tab === 'posicoes'">
            <HoldingsList
              v-if="rows.length || holdings.problems.value.length"
              v-model:opened="opened"
              :holdings="holdings"
            />
            <EmptyState
              v-else
              icon="i-ph-wallet-bold"
              title="Você não tem nenhum papel agora"
              description="Suas vendas e seus proventos continuam nas outras abas."
              :actions="[{ label: 'Lançar uma compra', to: '/carteira/lancar' }]"
            />
          </template>
          <HoldingsPerformance
            v-else-if="tab === 'desempenho'"
            :groups="groups"
          />
          <HoldingsIncome
            v-else-if="tab === 'proventos'"
            :rows="rows"
          />
          <HoldingsRisk
            v-else-if="tab === 'risco'"
            :rows="rows"
            :groups="groups"
            :summary="summary"
          />
          <HoldingsSales v-else />
        </template>
      </template>
    </DataState>
  </div>
</template>
