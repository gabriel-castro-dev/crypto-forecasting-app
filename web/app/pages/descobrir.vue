<script setup lang="ts">
import { until } from '@vueuse/core'
import type { AssetListItem, Market } from '~/types/api'
import { MARKET_OPTIONS } from '~/utils/assets'
import { closedOn } from '~/utils/br-format'
import { CLASS_OPTIONS, LIST_OPTIONS, PAGE_SIZE, readDiscoverQuery, writeDiscoverQuery, type DiscoverState } from '~/utils/discover'

/** Descobrir: busca e listas do último dia fechado. Mercado, tipo, lista e busca ficam no endereço. */
useHead({ title: 'Descobrir' })

const route = useRoute()
const router = useRouter()
const state = computed(() => readDiscoverQuery(route.query))
const { market, remember } = useDiscoverMarket(() => state.value.market)

function change(patch: Partial<DiscoverState>) {
  void router.replace({ path: '/descobrir', query: writeDiscoverQuery({ ...state.value, market: market.value, ...patch }) })
}

const marketChoice = computed({
  get: () => market.value ?? 'b3',
  set: (value: Market) => {
    remember(value)
    change({ market: value })
  },
})
const assetClass = computed({ get: () => state.value.assetClass, set: value => change({ assetClass: value }) })
const list = computed({ get: () => state.value.list, set: value => change({ list: value }) })

const term = ref(state.value.q)
watch(term, q => change({ q: q.trim() }))
watch(() => state.value.q, (q) => {
  if (q !== term.value.trim()) term.value = q
})
const search = useTemplateRef('search')
function clearSearch() {
  term.value = ''
  search.value?.inputRef?.focus()
}

// ---------- Lista ----------
const MAX_PER_REQUEST = 100
const filters = computed(() => `${market.value}:${market.value === 'b3' ? assetClass.value : 'todos'}:${list.value}`)
const shown = ref(PAGE_SIZE)
watch(filters, () => {
  shown.value = PAGE_SIZE
}, { flush: 'sync' })

const api = useApi()
const assets = useApiData<{ total: number, items: AssetListItem[] }>(
  () => `asset-list:${filters.value}:${shown.value}`,
  async () => {
    if (!market.value) {
      // Quando o mercado for conhecido, a chave muda e outra leitura começa.
      await until(market).not.toBeNull()
      return null
    }
    const query = {
      market: market.value,
      list: list.value,
      class: market.value === 'b3' && assetClass.value !== 'todos' ? assetClass.value : undefined,
    }
    const offsets = Array.from({ length: Math.ceil(shown.value / MAX_PER_REQUEST) }, (_, i) => i * MAX_PER_REQUEST)
    const pages = await Promise.all(offsets.map(offset => api.get('/api/v1/assets/lists', {
      params: { query: { ...query, offset, limit: Math.min(MAX_PER_REQUEST, shown.value - offset) } },
    })))
    return { total: pages[0]!.total, items: pages.flatMap(page => page.items) }
  },
  { keepPrevious: true },
)
const listLabel = computed(() => LIST_OPTIONS.find(option => option.value === list.value)!.label)
const tradeDate = computed(() => assets.data.value?.items.reduce((latest, item) => (item.trade_date > latest ? item.trade_date : latest), ''))
const behind = useMarketDelay()
// Enquanto o mercado troca, a tabela ainda é do anterior.
const shownMarket = computed(() => assets.data.value?.items[0]?.market ?? marketChoice.value)

const EMPTY_TEXT = {
  most_traded: 'Nenhum ativo deste tipo foi negociado no último dia fechado.',
  gainers: 'Nenhum ativo com mais de 1 milhão negociado subiu no último dia fechado.',
  losers: 'Nenhum ativo com mais de 1 milhão negociado caiu no último dia fechado.',
}
</script>

<template>
  <div>
    <!-- A tela já tem o próprio campo de busca. -->
    <ScreenHeader
      title="Descobrir"
      :search="false"
    >
      <template #actions>
        <SegmentedControl
          v-if="market"
          v-model="marketChoice"
          class="max-[359px]:*:px-1.5"
          :options="MARKET_OPTIONS"
          label="Mercado"
        />
      </template>
    </ScreenHeader>

    <div class="grid grid-cols-[minmax(0,1fr)] gap-4">
      <UInput
        ref="search"
        v-model="term"
        type="search"
        icon="i-ph-magnifying-glass-bold"
        :placeholder="marketChoice === 'b3' ? 'Nome ou código, como ITUB4' : 'Nome ou código, como BTC'"
        aria-label="Buscar ativo por nome ou código"
        autocomplete="off"
        maxlength="40"
        :ui="{ base: 'min-h-[3.375rem] ps-[3.125rem] text-base [&::-webkit-search-cancel-button]:hidden', trailing: 'pe-1', leading: 'ps-4', leadingIcon: 'size-[1.375rem] text-default' }"
      >
        <template
          v-if="term"
          #trailing
        >
          <UButton
            color="neutral"
            variant="ghost"
            icon="i-ph-x-bold"
            aria-label="Limpar busca"
            @click="clearSearch"
          />
        </template>
      </UInput>

      <DiscoverSearchResults
        v-if="term.trim()"
        :term="term"
        @clear="clearSearch"
      />

      <template v-else>
        <!-- No celular, as opções vão até a borda da tela para mostrar que rolam. -->
        <div class="flex flex-wrap items-center justify-between gap-3 max-md:-mr-4 max-md:*:min-w-full max-md:*:rounded-r-none">
          <SegmentedControl
            v-if="marketChoice === 'b3'"
            v-model="assetClass"
            :options="CLASS_OPTIONS"
            label="Tipo de ativo"
          />
          <SegmentedControl
            v-if="assets.phase.value !== 'unavailable'"
            v-model="list"
            :options="LIST_OPTIONS"
            label="Lista"
          />
        </div>

        <DataState
          :source="assets"
          loading-label="Carregando a lista…"
          error-title="Não conseguimos carregar a lista"
          unavailable-title="As listas do mercado ainda não estão disponíveis"
        >
          <template #skeleton>
            <div class="grid gap-5 py-3">
              <USkeleton
                v-for="i in 8"
                :key="i"
                class="h-10 w-full"
              />
            </div>
          </template>
          <template #unavailable>
            <DiscoverSomeAssets
              :market="marketChoice"
              :asset-class="marketChoice === 'b3' && assetClass !== 'todos' ? assetClass : undefined"
            />
          </template>
          <template #default="{ data }">
            <EmptyState
              v-if="!data.items.length"
              title="Nada nesta lista"
              :description="EMPTY_TEXT[list]"
            />
            <div
              v-else
              class="grid grid-cols-[minmax(0,1fr)] gap-3"
            >
              <DiscoverAssetTable
                :market="shownMarket"
                :items="data.items"
                :caption="listLabel"
              />
              <div class="flex min-h-11 items-center justify-between gap-4">
                <div class="ic-meta">
                  <DataDate
                    class="inline!"
                    :text="shownMarket === 'b3' && behind || !tradeDate ? null : closedOn(tradeDate)"
                    :trade-date="tradeDate"
                    :stale="shownMarket === 'b3' && behind > 0"
                    :sessions-behind="behind"
                  />
                  {{ data.items.length }} de {{ data.total }} ativos.
                  <template v-if="shownMarket === 'crypto'">
                    Em cripto, o dia fecha às 21h de Brasília.
                  </template>
                  <template v-if="list !== 'most_traded'">
                    Só entram ativos com mais de {{ shownMarket === 'b3' ? 'R$' : 'US$' }} 1 milhão negociado no dia.
                  </template>
                </div>
                <UButton
                  v-if="data.items.length < data.total"
                  class="shrink-0"
                  color="neutral"
                  variant="outline"
                  label="Mostrar mais"
                  :loading="assets.updating.value"
                  @click="shown += PAGE_SIZE"
                />
              </div>
            </div>
          </template>
        </DataState>
      </template>
    </div>
  </div>
</template>
