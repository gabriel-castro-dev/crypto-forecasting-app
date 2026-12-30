<script setup lang="ts">
import { messageOf } from '~/utils/api-errors'
import { formatDay } from '~/utils/br-format'
import { formatUnits } from '~/utils/br-number'

/** O que não bate com a B3, um problema por vez: primeiro os códigos, depois as quantidades. */
const api = useApi()
const portfolio = usePortfolioSummary()
const portfolioChanged = usePortfolioChanged()
const { hidden } = useHiddenValues()

const skipped = ref<string[]>([])
const issues = computed(() => portfolio.data.value?.summary?.open_issues)
const unrecognized = computed(() => issues.value?.unrecognized.find(item => !skipped.value.includes(`code:${item.source_symbol}`)))
const difference = computed(() => (unrecognized.value ? undefined : issues.value?.differences.find(item => !skipped.value.includes(`units:${item.symbol}`))))

const title = computed(() => (unrecognized.value ? 'Um ativo precisa de você' : 'Uma quantidade não bate'))
useHead({ title })

const busy = ref(false)
const problem = ref<string | null>(null)
const done = ref('')
/** A cópia do aparelho pode mostrar um problema já resolvido: só dá para agir com o dado novo. */
const blocked = computed(() => busy.value || portfolio.updating.value)

const missing = computed(() => (difference.value ? difference.value.reported_quantity - difference.value.computed_quantity : 0))

async function act(send: (portfolioId: string) => Promise<unknown>, message: string) {
  const id = portfolio.data.value?.id
  if (!id) return
  busy.value = true
  problem.value = null
  try {
    await send(id)
    done.value = message
    await portfolioChanged()
  } catch (error) {
    problem.value = messageOf(error)
  } finally {
    busy.value = false
  }
}

const resolve = (source: string, symbol: string) => act(
  id => api.post('/api/v1/portfolios/{portfolio_id}/resolutions', {
    params: { path: { portfolio_id: id } },
    body: [{ source_symbol: source, symbol, later: false }],
  }),
  `${source} agora conta como ${symbol}.`,
)

const useReported = (symbol: string) => act(
  id => api.post('/api/v1/portfolios/{portfolio_id}/differences/{symbol}/adjust', { params: { path: { portfolio_id: id, symbol } } }),
  `Quantidade de ${symbol} ajustada.`,
)

async function skip(key: string) {
  skipped.value.push(key)
  if (!unrecognized.value && !difference.value) await navigateTo('/carteira')
}
</script>

<template>
  <div>
    <ScreenHeader
      :title="title"
      :back="{ label: 'Carteira', to: '/carteira' }"
    />
    <DataState
      :source="portfolio"
      loading-label="Carregando sua carteira…"
      error-title="Não conseguimos carregar sua carteira"
      unavailable-title="Sua carteira ainda não está disponível"
    >
      <div class="grid max-w-[600px] gap-5">
        <AppNotice
          v-if="problem"
          kind="error"
          title="Não conseguimos salvar"
          :description="problem"
        />
        <AppNotice
          v-else-if="done"
          kind="done"
          :title="done"
        />

        <ImportUnrecognized
          v-if="unrecognized"
          :key="unrecognized.source_symbol"
          :item="unrecognized"
          :busy="blocked"
          @answer="resolve(unrecognized.source_symbol, $event)"
          @later="skip(`code:${unrecognized.source_symbol}`)"
        />

        <template v-else-if="difference">
          <h2 class="text-xl leading-[1.35]">
            <span translate="no">{{ difference.symbol }}</span>: calculamos
            <PersonalText :parts="[{ units: difference.computed_quantity }]" />, a B3 informa
            <PersonalText :parts="[{ units: difference.reported_quantity }]" />
          </h2>
          <dl class="ic-panel px-4 py-2 md:px-5">
            <div class="flex items-center justify-between gap-4 py-3">
              <dt class="text-toned">
                Nossa conta<span class="ic-meta block">soma dos lançamentos</span>
              </dt>
              <dd class="text-[1.375rem] font-semibold">
                <PersonalText :parts="[{ units: difference.computed_quantity }]" />
              </dd>
            </div>
            <div class="flex items-center justify-between gap-4 border-t border-line py-3">
              <dt class="text-toned">
                Na B3<span class="ic-meta block">arquivo de Posição, {{ formatDay(difference.reported_date) }}</span>
              </dt>
              <dd class="text-[1.375rem] font-semibold">
                <PersonalText :parts="[{ units: difference.reported_quantity }]" />
              </dd>
            </div>
          </dl>
          <p class="text-toned">
            {{ missing > 0
              ? 'Pode faltar uma compra antiga, uma bonificação ou uma transferência entre corretoras.'
              : 'Pode faltar uma venda, um grupamento ou uma transferência entre corretoras.' }}
          </p>
          <div class="grid gap-3 md:flex">
            <UButton
              :to="{ path: '/carteira/lancar', query: { market: 'b3', symbol: difference.symbol } }"
              label="Lançar o que falta"
            />
            <UButton
              color="neutral"
              variant="outline"
              :loading="busy"
              :disabled="blocked"
              :label="busy ? 'Salvando…' : hidden ? 'Usar o número da B3' : `Usar ${formatUnits(difference.reported_quantity)}`"
              @click="useReported(difference.symbol)"
            />
          </div>
          <p class="ic-meta">
            Usar o número da B3 cria um ajuste de <PersonalText :parts="[missing < 0 ? '−' : '+', { units: Math.abs(missing) }]" />
            pelo seu preço médio atual. Seu rendimento passado pode ficar menos exato.
          </p>
          <UButton
            variant="ghost"
            class="-ml-2.5 justify-self-start"
            :disabled="busy"
            label="Deixar para depois"
            @click="skip(`units:${difference.symbol}`)"
          />
        </template>

        <EmptyState
          v-else
          icon="i-lucide-circle-check"
          title="Nada para conferir"
          description="Todos os ativos foram reconhecidos e as quantidades batem com o último arquivo de Posição."
          :actions="[{ label: 'Ver carteira', to: '/carteira' }]"
        />
      </div>
    </DataState>
  </div>
</template>
