<script setup lang="ts">
import type { Position } from '~/types/portfolio'
import { assetUnit } from '~/utils/asset-label'
import { formatShare } from '~/utils/br-format'
import { toneOf } from '~/utils/format'
import { applyToPosition, type LivePrice } from '~/utils/live-prices'

/** O que a pessoa tem deste ativo na carteira real. Só existe para a B3; em 503, não aparece. */
const props = defineProps<{ symbol: string, livePrice?: LivePrice | null }>()

const position = usePortfolioPosition(() => props.symbol)

/** Peso em tudo que a pessoa tem, como na Carteira; o do `/summary` é só dentro da bolsa. */
const wealth = usePortfolioWealth()
const weight = (value: number | null | undefined) => {
  const total = wealth.data.value?.wealth?.total
  return total && value != null ? value / total * 100 : null
}

const live = (position: Position) => applyToPosition(position, props.livePrice ?? undefined)
const tone = (position: Position) => toneOf(live(position).result_pct)

const ENTRY = '/carteira/lancar'
const canEnter = useRouteExists(ENTRY)
const shown = computed(() => position.phase.value !== 'unavailable' && (position.phase.value !== 'missing' || canEnter))
const entry = computed(() => ({ path: ENTRY, query: { market: 'b3', symbol: props.symbol } }))
</script>

<template>
  <section v-if="shown">
    <h2
      v-if="position.phase.value !== 'missing'"
      class="ic-h2 mb-1"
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
        <dl class="ic-facts *:nth-[-n+2]:border-t-0">
          <dt>Você tem</dt>
          <dd>
            <PersonalNumber
              :value="data.quantity"
              :decimals="Number.isInteger(data.quantity) ? 0 : 2"
            />
            {{ assetUnit(data.asset_class, data.quantity) }}
          </dd>
          <dt>Valor hoje</dt>
          <dd>
            <MoneyValue
              :value="live(data).value"
              personal
            />
          </dd>
          <dt>Você pagou, em média</dt>
          <dd>
            <MoneyValue
              :value="data.average_price"
              personal
            />
          </dd>
          <dt>Resultado, sem proventos</dt>
          <dd :class="{ 'text-rise': tone(data) === 'up', 'text-fall': tone(data) === 'down' }">
            <template v-if="live(data).result != null">
              <MoneyValue
                :value="live(data).result"
                sign
                personal
              /> (<ChangeValue
                :value="live(data).result_pct"
                :decimals="1"
              />)
            </template>
            <ChangeValue
              v-else
              :value="live(data).result_pct"
              :decimals="1"
            />
          </dd>
          <template v-if="weight(data.value) !== null">
            <dt>Peso na carteira</dt>
            <dd class="num">
              {{ formatShare(weight(data.value)) }}
            </dd>
          </template>
        </dl>
        <UButton
          v-if="canEnter"
          :to="entry"
          class="mt-1 -ml-2.5"
          variant="ghost"
          label="Lançar compra ou venda"
        />
      </template>
      <template #missing>
        <UButton
          :to="entry"
          class="-ml-2.5"
          variant="ghost"
          icon="i-ph-plus-bold"
          label="Já tenho este ativo"
        />
      </template>
    </DataState>
  </section>
</template>
