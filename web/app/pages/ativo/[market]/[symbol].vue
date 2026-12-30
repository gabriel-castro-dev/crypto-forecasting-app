<script setup lang="ts">
import type { AssetIndicators, Market } from '~/types/api'
import { assetLabel } from '~/utils/asset-label'
import { backTarget } from '~/utils/nav'
import { pickRange } from '~/utils/price-range'

/** Página do ativo: quanto vale e o que pode acontecer (Design.md, seções 7 e 8). */
definePageMeta({ validate: route => ['b3', 'crypto'].includes(String((route.params as { market: string }).market)) })

const route = useRoute()
const params = route.params as { market: Market, symbol: string }
// O Nuxt recria a página quando o endereço do ativo muda.
const market = params.market
const symbol = params.symbol.toUpperCase()
const currency = market === 'b3' ? 'BRL' : 'USD'
const { code } = assetLabel({ market, symbol })
const back = backTarget(window.history.state?.back, '/descobrir')

useHead({ title: code })

const api = useApi()
const path = { market, symbol }
const asset = useApiData(`asset:${market}:${symbol}`, () => api.get('/api/v1/assets/{market}/{symbol}', { params: { path } }))

const ranges = useAssetRanges(market, symbol)
const sessions = ref<number | null>(null)
const range = computed(() => pickRange(ranges.data.value, sessions.value, market))

const { preferences, update } = usePreferences()
const advanced = computed({
  get: () => preferences.value?.advanced_mode ?? false,
  set: value => void update({ advanced_mode: value }),
})
const indicators = useApiData<AssetIndicators>(
  () => `asset-indicators:${market}:${symbol}:${advanced.value}`,
  () => (advanced.value
    ? api.get('/api/v1/assets/{market}/{symbol}/indicators', { params: { path, query: { limit: 800 } } })
    : Promise.resolve(null)),
)
</script>

<template>
  <div>
    <ScreenHeader
      :title="code"
      :back="back"
      hide-title
      search
    />

    <div class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9">
      <DataState
        :source="asset"
        loading-label="Carregando o ativo…"
        error-title="Não conseguimos carregar este ativo"
        unavailable-title="Os dados deste ativo ainda não estão disponíveis"
      >
        <template #skeleton>
          <div class="grid gap-3">
            <USkeleton class="h-7 w-48" />
            <USkeleton class="h-12 w-56" />
            <USkeleton class="h-5 w-40" />
          </div>
        </template>
        <template #default="{ data }">
          <AssetSummary :asset="data" />
        </template>
        <template #missing>
          <EmptyState
            :title="`Não encontramos ${code}`"
            description="Confira a grafia ou busque pelo nome da empresa."
            :actions="[{ label: 'Ver o mercado', to: '/descobrir' }]"
          />
        </template>
      </DataState>

      <!-- No HTML, faixa e carteira vêm antes do gráfico; no desktop elas ficam à direita. -->
      <div
        v-if="asset.phase.value !== 'missing'"
        class="grid grid-cols-[minmax(0,1fr)] items-start gap-7 md:gap-9 wide:grid-cols-[minmax(0,1.75fr)_minmax(0,1fr)] wide:gap-x-10"
      >
        <div class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9 wide:order-2">
          <AssetRangePanel
            v-model="sessions"
            :source="ranges"
            :market="market"
            :currency="currency"
            :trade-date="asset.data.value?.last_bar?.trade_date"
          />
          <AssetPositionPanel
            v-if="market === 'b3'"
            :symbol="symbol"
          />
        </div>
        <div class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9">
          <AssetChartPanel
            v-model:advanced="advanced"
            :market="market"
            :symbol="symbol"
            :code="code"
            :currency="currency"
            :range="range"
            :indicators="indicators"
          />
          <template v-if="advanced">
            <AssetIndicators :source="indicators" />
            <AssetRangeTable
              v-if="ranges.data.value"
              :ranges="ranges.data.value"
              :market="market"
            />
          </template>
          <AssetSignals
            v-if="market === 'b3'"
            :symbol="symbol"
          />
          <AssetPayouts
            v-if="market === 'b3'"
            :symbol="symbol"
            :asset-class="asset.data.value?.asset_class ?? 'stock'"
          />
        </div>
      </div>
    </div>
  </div>
</template>
