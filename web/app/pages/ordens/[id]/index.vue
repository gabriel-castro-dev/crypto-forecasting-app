<script setup lang="ts">
import type { OrderDetail } from '~/types/orders'
import { currencyOf, formatDay, formatTime } from '~/utils/br-format'
import { decimalsOf } from '~/utils/br-number'
import { eventLabel, orderAction, orderLine, orderPageTitle, simulationStory } from '~/utils/orders'

/** Uma ordem: o que fazer agora e o que já aconteceu. */
const route = useRoute()
const api = useApi()
const id = computed(() => String((route.params as { id: string }).id))

const source = useApiData(() => `order:${id.value}`, () => api.get('/api/v1/orders/{order_id}', { params: { path: { order_id: id.value } } }))
const { data } = useNuxtData<OrderDetail>(`order:${id.value}`)
const order = computed(() => source.data.value)
const simulated = computed(() => order.value?.executor === 'simulated')
const currency = computed(() => currencyOf(order.value?.currency))
const executed = computed(() => order.value?.executed_price != null)

const title = computed(() => (order.value ? orderPageTitle(order.value) : 'Ordem'))
useHead({ title })
const back = computed(() => ({ label: 'Ordens', to: order.value ? `/ordens?tipo=${simulated.value ? 'simulacao' : 'corretora'}` : '/ordens' }))

const { busy, problem, cancel, notExecuted } = useOrderActions(async (changed) => {
  data.value = changed
  if (simulated.value) await account.refresh()
})

// Saldo fictício: só apoio. Sem ele, a ordem continua na tela.
const account = useApiData('simulations', () => api.get('/api/v1/simulations'))
const freeBalance = computed(() => (simulated.value ? account.data.value?.find(row => row.market === order.value?.market)?.free_balance : undefined))

const justRecorded = computed(() => route.query.feito === '1' && executed.value && !simulated.value)
const hasPortfolio = useRouter().getRoutes().some(row => row.path === '/carteira')
</script>

<template>
  <div>
    <ScreenHeader
      :title="title"
      :back="back"
    />
    <DataState
      :source="source"
      loading-label="Carregando a ordem…"
      error-title="Não conseguimos carregar esta ordem"
      unavailable-title="Ordens ainda não estão disponíveis"
    >
      <template #missing>
        <EmptyState
          title="Não encontramos esta ordem"
          description="Ela pode ser de outra conta."
          icon="i-lucide-receipt-text"
          :actions="[{ label: 'Ver minhas ordens', to: '/ordens' }]"
        />
      </template>
      <template #default="{ data: row }">
        <div class="grid max-w-[640px] grid-cols-[minmax(0,1fr)] gap-6">
          <AppNotice
            v-if="justRecorded"
            kind="done"
            title="Carteira atualizada"
          >
            Lançamos {{ row.side === 'buy' ? 'a compra' : 'a venda' }} de <span translate="no">{{ row.symbol }}</span> na sua carteira.
            <template
              v-if="hasPortfolio"
              #actions
            >
              <UButton
                to="/carteira"
                label="Ver carteira"
              />
            </template>
          </AppNotice>

          <OrderBrokerData
            v-if="row.state === 'handed_off'"
            :order="row"
          />
          <section
            v-else
            :class="simulated ? 'ic-sim' : 'ic-panel'"
            class="p-5"
          >
            <div class="mb-2 flex items-start justify-between gap-3">
              <h2 class="ic-h2">
                {{ orderAction(row) }} <span translate="no">{{ row.symbol }}</span>
              </h2>
              <SimulatedTag v-if="simulated" />
              <OrderStateBadge
                v-else
                :state="row.state"
              />
            </div>
            <p class="mb-2 text-toned">
              {{ simulated ? simulationStory(row) : orderLine(row) }}
            </p>
            <OrderFacts>
              <template v-if="executed">
                <OrderFact label="Quantidade executada">
                  <PersonalNumber
                    :value="row.executed_quantity"
                    :decimals="decimalsOf(row.executed_quantity ?? 0)"
                  />
                </OrderFact>
                <OrderFact label="Preço">
                  <MoneyValue
                    :value="row.executed_price"
                    :currency="currency"
                  />
                </OrderFact>
                <OrderFact label="Custos">
                  <MoneyValue
                    :value="row.executed_costs"
                    :currency="currency"
                    :decimals="2"
                  />
                </OrderFact>
              </template>
              <OrderFact :label="executed ? 'Total' : row.order_type === 'limit' ? (row.side === 'buy' ? 'Total máximo' : 'Total mínimo') : 'Total aproximado'">
                <MoneyValue
                  :value="row.total"
                  :currency="currency"
                  :decimals="2"
                  personal
                />
              </OrderFact>
              <OrderFact
                v-if="freeBalance !== undefined"
                label="Saldo simulado livre"
              >
                <MoneyValue
                  :value="freeBalance"
                  :currency="currency"
                  :decimals="2"
                  personal
                />
              </OrderFact>
            </OrderFacts>
          </section>

          <AppNotice
            v-if="problem"
            kind="error"
            title="Não conseguimos mudar a ordem"
            :description="problem"
          />

          <AppNotice
            v-if="row.needs_answer"
            kind="next"
            :title="row.state === 'expired' ? 'Esta ordem venceu. Você chegou a executar?' : 'Depois de executar, avise aqui'"
            description="Sua carteira só muda quando você confirmar."
          >
            <template #actions>
              <UButton
                :to="`/ordens/${row.id}/executada`"
                label="Já executei"
              />
              <UButton
                v-if="row.state === 'expired'"
                variant="ghost"
                :loading="busy !== null"
                label="Não executei"
                @click="notExecuted(row.id)"
              />
              <UButton
                v-else-if="row.can_cancel"
                variant="ghost"
                :loading="busy !== null"
                :label="busy ? 'Cancelando…' : 'Cancelar ordem'"
                @click="cancel(row.id)"
              />
            </template>
          </AppNotice>
          <div
            v-else
            class="flex flex-wrap gap-3 max-md:*:flex-auto"
          >
            <UButton
              v-if="row.can_mark_executed"
              :to="`/ordens/${row.id}/executada`"
              color="neutral"
              variant="outline"
              label="Já executei"
            />
            <UButton
              v-if="simulated"
              :to="back.to"
              label="Ver simulações"
            />
            <UButton
              v-if="row.can_cancel"
              color="neutral"
              variant="outline"
              :loading="busy !== null"
              :label="busy ? 'Cancelando…' : 'Cancelar simulação'"
              @click="cancel(row.id)"
            />
          </div>

          <section>
            <h2 class="ic-h2 mb-2">
              Histórico
            </h2>
            <ol class="grid gap-1.5 text-[0.9375rem]">
              <li
                v-for="event in row.events"
                :key="`${event.event}${event.at}`"
                class="flex flex-wrap justify-between gap-x-4"
              >
                <span>{{ eventLabel(event.event) }}</span>
                <span class="num text-toned">{{ formatDay(event.at) }}, {{ formatTime(event.at) }}</span>
              </li>
            </ol>
          </section>
        </div>
      </template>
    </DataState>
  </div>
</template>
