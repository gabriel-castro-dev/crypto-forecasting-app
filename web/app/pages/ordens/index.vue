<script setup lang="ts">
import { useLocalStorage } from '@vueuse/core'
import type { Market } from '~/types/api'
import { MARKET_OPTIONS } from '~/utils/assets'
import { currencyOf, formatDay } from '~/utils/br-format'
import { defaultTab, isOrderTab, ofExecutor, orderAction, priceLine, type OrderTab } from '~/utils/orders'

/** Ordens: o que está pendente? Real e simulado em abas separadas, nunca na mesma lista. */
useHead({ title: 'Ordens' })
const route = useRoute()
const router = useRouter()
const api = useApi()

const orders = useApiData('orders', () => api.get('/api/v1/orders'))
const simulations = useApiData('simulations', () => api.get('/api/v1/simulations'))

const TABS: { value: OrderTab, label: string }[] = [
  { value: 'corretora', label: 'Para a corretora' },
  { value: 'simulacao', label: 'Simulação' },
]
const lastTab = useLocalStorage<string>('ic:orders-tab', '')
const tab = computed<OrderTab>({
  get: () => (isOrderTab(route.query.tipo) ? route.query.tipo : defaultTab(orders.data.value ?? [], lastTab.value)),
  set: (tipo) => {
    lastTab.value = tipo
    void router.replace({ query: { ...route.query, tipo } })
  },
})

const prepared = computed(() => ofExecutor(orders.data.value ?? [], 'prepared'))
const waiting = computed(() => prepared.value.filter(order => order.needs_answer))
const history = computed(() => prepared.value.filter(order => !order.needs_answer))
const simulated = computed(() => ofExecutor(orders.data.value ?? [], 'simulated'))

const chosenMarket = ref<Market | null>(null)
const market = computed<Market>({
  get: () => chosenMarket.value ?? simulated.value[0]?.market ?? 'b3',
  set: (value) => {
    chosenMarket.value = value
  },
})
const simulatedHere = computed(() => simulated.value.filter(order => order.market === market.value))

const newOrder = computed(() => ({ path: '/ordens/nova', query: { modo: tab.value === 'corretora' ? 'preparar' : 'simular' } }))
const { busy, problem, notExecuted } = useOrderActions(() => orders.refresh())
</script>

<template>
  <div>
    <ScreenHeader title="Ordens">
      <template #actions>
        <!-- No celular, só o ícone. -->
        <UButton
          v-if="orders.phase.value !== 'unavailable'"
          :to="newOrder"
          icon="i-ph-plus-bold"
          class="max-md:size-12 max-md:p-0"
        >
          <span class="max-md:sr-only">Nova ordem</span>
        </UButton>
      </template>
    </ScreenHeader>

    <DataState
      :source="orders"
      loading-label="Carregando suas ordens…"
      error-title="Não conseguimos carregar suas ordens"
      unavailable-title="Ordens ainda não estão disponíveis"
    >
      <SegmentedControl
        v-model="tab"
        class="max-md:flex max-md:*:flex-1"
        :options="TABS"
        label="Tipo de ordem"
      />

      <div
        v-if="tab === 'corretora'"
        class="mt-8 grid grid-cols-[minmax(0,1fr)] gap-9 md:mt-10 md:gap-10"
      >
        <AppNotice
          v-if="problem"
          kind="error"
          title="Não conseguimos mudar a ordem"
          :description="problem"
        />
        <section v-if="waiting.length">
          <h2 class="ic-h2 mb-1.5">
            {{ waiting.every(order => order.state === 'handed_off') ? 'Falta digitar na corretora' : 'Falta sua resposta' }}
          </h2>
          <ul>
            <li
              v-for="order in waiting"
              :key="order.id"
              class="grid grid-cols-[3.875rem_minmax(0,1fr)] items-center gap-x-3.5 gap-y-2.5 border-t border-line py-[0.6875rem] first:border-t-0 wide:grid-cols-[3.875rem_minmax(0,1fr)_auto]"
            >
              <ClassTile
                :asset-class="order.asset_class"
                :code="order.symbol"
              />
              <div class="min-w-0">
                <h3 class="ic-h3">
                  {{ orderAction(order) }} <span translate="no">{{ order.symbol }}</span>
                </h3>
                <p class="leading-[1.35] text-toned">
                  <template v-if="order.state === 'expired'">
                    Venceu em {{ formatDay(order.valid_until) }}. Você chegou a executar?
                  </template>
                  <template v-else>
                    {{ priceLine(order) }}, {{ order.limit_price == null ? 'total aproximado' : 'total' }} de <MoneyValue
                      :value="order.total"
                      :currency="currencyOf(order.currency)"
                      :decimals="2"
                      personal
                    />. Preparada em {{ formatDay(order.confirmed_at) }}, vale até {{ formatDay(order.valid_until) }}.
                  </template>
                </p>
              </div>
              <div class="flex flex-wrap gap-2 max-wide:col-start-2">
                <UButton
                  :to="`/ordens/${order.id}/executada`"
                  label="Já executei"
                  :aria-label="`Já executei: ${orderAction(order)} ${order.symbol}`"
                />
                <UButton
                  v-if="order.state === 'expired'"
                  color="neutral"
                  variant="outline"
                  :loading="busy === `not-executed:${order.id}`"
                  :disabled="busy !== null"
                  label="Não executei"
                  :aria-label="`Não executei: ${orderAction(order)} ${order.symbol}`"
                  @click="notExecuted(order.id)"
                />
                <UButton
                  v-else
                  :to="`/ordens/${order.id}`"
                  color="neutral"
                  variant="outline"
                  label="Ver dados"
                  :aria-label="`Ver dados: ${orderAction(order)} ${order.symbol}`"
                />
              </div>
            </li>
          </ul>
        </section>
        <section v-if="history.length">
          <h2 class="ic-h2 mb-1.5">
            Histórico
          </h2>
          <OrderList :orders="history" />
        </section>
        <EmptyState
          v-if="!prepared.length"
          icon="i-ph-receipt-bold"
          title="Nenhuma ordem para a corretora"
          description="Escolha um ativo e montamos os dados para você digitar no app da sua corretora."
          :actions="[{ label: 'Escolher um ativo', to: '/descobrir' }]"
        />
      </div>

      <div
        v-else
        class="mt-8 grid grid-cols-[minmax(0,1fr)] gap-9 md:mt-10 md:gap-10"
      >
        <div class="grid grid-cols-[minmax(0,1fr)] gap-4">
          <SegmentedControl
            v-model="market"
            class="justify-self-start"
            :options="MARKET_OPTIONS"
            label="Mercado da simulação"
          />
          <DataState
            :source="simulations"
            loading-label="Carregando a carteira simulada…"
            error-title="Não conseguimos carregar a carteira simulada"
            unavailable-title="A carteira simulada ainda não está disponível"
          >
            <template #default="{ data }">
              <template
                v-for="account in data"
                :key="account.market"
              >
                <OrderSimulatedAccount
                  v-if="account.market === market"
                  :account="account"
                  :has-orders="simulatedHere.length > 0"
                  @changed="simulations.refresh()"
                />
              </template>
            </template>
          </DataState>
        </div>
        <section>
          <h2 class="ic-h2 mb-3">
            Ordens simuladas
          </h2>
          <OrderList
            v-if="simulatedHere.length"
            :orders="simulatedHere"
            simulated
          />
          <EmptyState
            v-else
            class="ic-sim bg-transparent"
            icon="i-ph-flask-bold"
            title="Nenhuma simulação ainda"
            description="Escolha um ativo e treine com dinheiro fictício. Nada é enviado à corretora."
            :actions="[{ label: 'Escolher um ativo', to: { path: '/descobrir', query: { mercado: market } } }]"
          />
        </section>
      </div>
    </DataState>
  </div>
</template>
