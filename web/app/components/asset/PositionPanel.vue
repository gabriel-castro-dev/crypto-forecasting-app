<script setup lang="ts">
import type { Position } from '~/types/api'
import { assetUnit } from '~/utils/asset-label'
import { formatShare } from '~/utils/br-format'

/** O que a pessoa tem deste ativo na carteira real. Só existe para a B3. */
const props = defineProps<{ symbol: string }>()

const api = useApi()
const position = useApiData<Position>(
  () => `asset-position:${props.symbol}`,
  async () => {
    const portfolio = (await api.get('/api/v1/portfolios')).find(item => item.kind === 'real')
    if (!portfolio) return null
    const summary = await api.get('/api/v1/portfolios/{portfolio_id}/summary', { params: { path: { portfolio_id: portfolio.id } } })
    return summary.positions.find(item => item.market === 'b3' && item.symbol === props.symbol) ?? null
  },
)

const ENTRY = '/carteira/lancar'
const canEnter = useRouteExists(ENTRY)
const entry = computed(() => ({ path: ENTRY, query: { market: 'b3', symbol: props.symbol } }))
</script>

<template>
  <section v-if="position.phase.value !== 'missing' || canEnter">
    <h2
      v-if="position.phase.value !== 'missing'"
      class="ic-h2 mb-3"
    >
      Na sua carteira
    </h2>
    <DataState
      :source="position"
      loading-label="Carregando sua posição…"
      error-title="Não conseguimos carregar sua posição"
      unavailable-title="Sua carteira ainda não está disponível"
    >
      <template #default="{ data }">
        <div class="ic-panel px-4 pt-2 pb-3 md:px-5">
          <dl class="*:flex *:min-h-11 *:items-center *:justify-between *:gap-4 *:border-t *:border-line *:first:border-t-0 [&_dd]:font-[550] [&_dt]:text-[0.9375rem] [&_dt]:text-toned">
            <div>
              <dt>Você tem</dt>
              <dd>
                <PersonalNumber
                  :value="data.quantity"
                  :decimals="Number.isInteger(data.quantity) ? 0 : 2"
                />
                {{ assetUnit(data.asset_class, data.quantity) }}
              </dd>
            </div>
            <div>
              <dt>Valor hoje</dt>
              <dd>
                <MoneyValue
                  :value="data.value"
                  personal
                />
              </dd>
            </div>
            <div>
              <dt>Preço médio</dt>
              <dd>
                <MoneyValue
                  :value="data.average_price"
                  personal
                />
              </dd>
            </div>
            <div>
              <dt>Resultado, sem proventos</dt>
              <dd>
                <ChangeValue
                  :value="data.result_pct"
                  :decimals="1"
                />
              </dd>
            </div>
            <div>
              <dt>Peso na carteira</dt>
              <dd class="num">
                {{ formatShare(data.weight_pct) }}
              </dd>
            </div>
          </dl>
          <UButton
            v-if="canEnter"
            :to="entry"
            class="mt-1 -ml-2.5"
            variant="ghost"
            icon="i-lucide-plus"
            label="Lançar compra ou venda"
          />
        </div>
      </template>
      <template #missing>
        <UButton
          :to="entry"
          class="-ml-2.5"
          variant="ghost"
          icon="i-lucide-plus"
          label="Já tenho este ativo"
        />
      </template>
    </DataState>
  </section>
</template>
