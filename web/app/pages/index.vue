<script setup lang="ts">
import { useLocalStorage, useMediaQuery } from '@vueuse/core'
import { messageOf } from '~/utils/api-errors'
import { awaitingPricesText } from '~/utils/live-prices'
import { legacyTarget } from '~/utils/legacy-routes'
import { nextStep, OUTDATED_AFTER_DAYS } from '~/utils/next-step'
import { SPLITS_SETTLED_KEY } from '~/utils/splits'

/** Início: como está meu dinheiro? Valor, o que mudou, um próximo passo, o ano e o que vai receber. */
const route = useRoute()
// Links muito antigos abriam o gráfico em `/?symbol=`.
if (route.query.symbol) await navigateTo(legacyTarget('/graficos', route.query), { replace: true })

useHead({ title: 'Início' })

const portfolio = usePortfolioSummary()
const income = usePortfolioIncome()
const orders = useOrdersToAnswer()
const summary = computed(() => portfolio.data.value?.summary ?? null)
/** Só o topo usa o preço do momento; o resto da tela fala do último pregão fechado. */
const live = useLivePortfolio(summary)
/** Cópia de quando ainda não havia carteira: esperar a resposta em vez de mostrar o convite. */
const doubtful = computed(() => portfolio.copy.value !== null && !summary.value)

const wide = useMediaQuery('(min-width: 1100px)')

const { id: accountId } = useAccount()
const unchanged = useLocalStorage(UNCHANGED_KEY, { sub: '', until: '' })
const { resolvedMonth, resolve: resolveSales } = useSalesResolved()
const { items: splitsSettled } = useDeviceList(SPLITS_SETTLED_KEY)
const step = computed(() => {
  // Espera as ordens para a faixa não trocar de assunto na frente da pessoa.
  if (orders.phase.value === 'loading') return null
  const found = nextStep({
    summary: summary.value,
    orders: orders.data.value ?? [],
    unchangedUntil: unchanged.value.sub === accountId.value ? unchanged.value.until : null,
    salesResolved: resolvedMonth.value,
    splitsSettled: splitsSettled.value,
  })
  return found?.kind === 'start' ? null : found
})
const api = useApi()
const answering = ref(false)
const answerProblem = ref<string | null>(null)
async function answerNotExecuted(orderId: string) {
  answering.value = true
  answerProblem.value = null
  try {
    await api.post('/api/v1/orders/{order_id}/not_executed', { params: { path: { order_id: orderId } } })
    await orders.refresh()
  } catch (error) {
    answerProblem.value = messageOf(error)
  } finally {
    answering.value = false
  }
}
function hideOutdated() {
  unchanged.value = { sub: accountId.value ?? '', until: new Date(Date.now() + OUTDATED_AFTER_DAYS * 86_400_000).toISOString() }
}
</script>

<template>
  <div>
    <ScreenHeader
      title="Início"
      portfolio
      profile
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
        <div
          v-else
          class="grid grid-cols-[minmax(0,1fr)] items-start gap-7 md:gap-9 wide:grid-cols-[minmax(0,1.75fr)_minmax(300px,1fr)] wide:gap-10"
        >
          <div class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9">
            <PortfolioValue
              label="Sua carteira"
              :summary="live.summary.value ?? summary"
              :live-note="live.note.value"
              :source="portfolio"
            />
            <HomeMarketLine
              class="-mt-5 md:-mt-7"
              :session-date="summary.session_date"
            />
            <PortfolioNextStep
              v-if="step && !wide"
              :step="step"
              :answering="answering"
              :problem="answerProblem"
              @unchanged="hideOutdated"
              @sales-resolved="resolveSales"
              @not-executed="answerNotExecuted"
            />
            <PortfolioChanges :summary="summary" />
            <PortfolioComparison
              v-if="summary.year"
              :year="summary.year"
            />
            <p
              v-else-if="summary.awaiting_prices?.length"
              class="max-w-[60ch] text-toned"
            >
              {{ awaitingPricesText(summary.awaiting_prices) }}
            </p>
          </div>
          <div class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9">
            <PortfolioNextStep
              v-if="step && wide"
              :step="step"
              :answering="answering"
              :problem="answerProblem"
              @unchanged="hideOutdated"
              @sales-resolved="resolveSales"
              @not-executed="answerNotExecuted"
            />
            <DataState
              :source="income"
              loading-label="Carregando seus proventos…"
              error-title="Não conseguimos carregar seus proventos"
              unavailable-title="Proventos ainda não estão disponíveis"
            >
              <template #default="{ data }">
                <PortfolioUpcoming
                  :income="data"
                  :limit="5"
                />
              </template>
            </DataState>
          </div>
        </div>
      </template>
    </DataState>
  </div>
</template>
