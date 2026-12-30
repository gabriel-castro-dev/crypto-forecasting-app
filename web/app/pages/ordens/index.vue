<script setup lang="ts">
import { useLocalStorage } from '@vueuse/core'
import type { Market } from '~/types/api'
import { MARKET_OPTIONS } from '~/utils/assets'
import { currencyOf, formatDay } from '~/utils/br-format'
import { defaultTab, isOrderTab, limitText, ofExecutor, orderAction, type OrderTab } from '~/utils/orders'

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
        <HideValuesButton />
        <UButton
          v-if="orders.phase.value !== 'unavailable'"
          :to="newOrder"
          icon="i-ph-plus-bold"
          label="Nova ordem"
        />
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
        :options="TABS"
        label="Tipo de ordem"
      />

      <div
        v-if="tab === 'corretora'"
        class="mt-7 grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9"
      >
        <AppNotice
          v-if="problem"
          kind="error"
          title="Não conseguimos mudar a ordem"
          :description="problem"
        />
        <section v-if="waiting.length">
          <h2 class="ic-h2 mb-3">
            Falta sua resposta
          </h2>
          <ul class="ic-panel">
            <li
              v-for="order in waiting"
              :key="order.id"
              class="flex flex-wrap items-center justify-between gap-4 border-t border-line p-4 first:border-t-0 md:px-5"
            >
              <div class="min-w-0 flex-[1_1_260px]">
                <h3 class="font-semibold">
                  {{ orderAction(order) }} <span translate="no">{{ order.symbol }}</span>
                </h3>
                <p class="text-[0.9375rem] text-toned">
                  <template v-if="order.state === 'expired'">
                    Venceu em {{ formatDay(order.valid_until) }}. Você chegou a executar?
                  </template>
                  <template v-else>
                    <template v-if="order.limit_price != null">
                      <span class="inline-block first-letter:uppercase">{{ limitText(order) }}</span> cada, total
                    </template><template v-else>
                      A preço do momento, total aproximado
                    </template> de <MoneyValue
                      :value="order.total"
                      :currency="currencyOf(order.currency)"
                      :decimals="2"
                      personal
                    />. Preparada em {{ formatDay(order.confirmed_at) }}, vale até {{ formatDay(order.valid_until) }}.
                  </template>
                </p>
              </div>
              <div class="flex gap-2 max-md:w-full max-md:*:flex-1">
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
                  label="Ver ordem"
                  :aria-label="`Ver ordem: ${orderAction(order)} ${order.symbol}`"
                />
              </div>
            </li>
          </ul>
        </section>
        <section v-if="history.length">
          <h2 class="ic-h2 mb-3">
            Histórico
          </h2>
          <OrderList :orders="history" />
        </section>
        <div
          v-if="!prepared.length"
          class="ic-panel"
        >
          <EmptyState
            icon="i-ph-receipt-bold"
            title="Nenhuma ordem para a corretora"
            description="Escolha um ativo e montamos os dados para você digitar no app da sua corretora."
            :actions="[{ label: 'Escolher um ativo', to: '/descobrir' }]"
          />
        </div>
      </div>

      <div
        v-else
        class="mt-7 grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9"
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
          <div
            v-else
            class="ic-sim"
          >
            <EmptyState
              icon="i-ph-flask-bold"
              title="Nenhuma simulação ainda"
              description="Escolha um ativo e treine com dinheiro fictício. Nada é enviado à corretora."
              :actions="[{ label: 'Escolher um ativo', to: { path: '/descobrir', query: { mercado: market } } }]"
            />
          </div>
        </section>
      </div>
    </DataState>
  </div>
</template>
