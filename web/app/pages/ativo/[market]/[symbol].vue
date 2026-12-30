<script setup lang="ts">
import type { Market } from '~/types/api'
import { ASSET_CLASS_LABEL } from '~/utils/assets'
import { currencyOf } from '~/utils/br-format'
import { backTarget } from '~/utils/nav'

/**
 * Página do ativo provisória: preço e variação para os dois mercados e, em cripto, os gráficos
 * e as previsões da v3 embaixo (Design.md, seção 8).
 */
definePageMeta({ validate: route => ['b3', 'crypto'].includes(String((route.params as { market: string }).market)) })

const route = useRoute()
const params = computed(() => route.params as { market: Market, symbol: string })
const market = computed(() => params.value.market)
const symbol = computed(() => params.value.symbol.toUpperCase())
const back = backTarget(window.history.state?.back, '/descobrir')

useHead({ title: symbol })

const api = useApi()
const asset = useApiData(
  () => `asset:${market.value}:${symbol.value}`,
  () => api.get('/api/v1/assets/{market}/{symbol}', { params: { path: { market: market.value, symbol: symbol.value } } }),
)
</script>

<template>
  <div>
    <ScreenHeader
      :title="symbol"
      :back="back"
      search
    />

    <div class="grid grid-cols-[minmax(0,1fr)] gap-9">
      <DataState
        :source="asset"
        loading-label="Carregando o ativo…"
        error-title="Não conseguimos carregar este ativo"
        unavailable-title="Os dados deste ativo ainda não estão disponíveis"
      >
        <template #default="{ data }">
          <p class="flex flex-wrap items-center gap-2 text-toned">
            {{ data.name }}
            <UBadge
              color="neutral"
              variant="outline"
              :label="ASSET_CLASS_LABEL[data.asset_class]"
            />
          </p>
          <template v-if="data.last_bar">
            <p class="ic-value mt-1">
              <MoneyValue
                :value="data.last_bar.close"
                :currency="currencyOf(data.currency)"
              />
            </p>
            <p class="mt-1.5 flex flex-wrap gap-2 text-[1.0625rem]">
              <ChangeValue :value="data.change_pct" />
              <span class="text-toned">{{ data.market === 'b3' ? 'no último pregão' : 'no último dia' }}</span>
            </p>
            <DataDate
              class="mt-2"
              :trade-date="data.last_bar.trade_date"
            />
          </template>
          <p
            v-else
            class="mt-2 text-toned"
          >
            Ainda não há preço para este ativo.
          </p>
        </template>
        <template #missing>
          <EmptyState
            :title="`Não encontramos ${symbol}`"
            description="Confira a grafia ou busque pelo nome da empresa."
            :actions="[{ label: 'Ver o mercado', to: '/descobrir' }]"
          />
        </template>
      </DataState>

      <template v-if="market === 'crypto'">
        <LegacyCharts />
        <LegacyForecasts />
      </template>
    </div>
  </div>
</template>
