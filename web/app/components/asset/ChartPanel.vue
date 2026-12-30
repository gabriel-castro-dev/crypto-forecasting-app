<script setup lang="ts">
import type { ApiData } from '~/composables/useApiData'
import type { AssetIndicators, Market } from '~/types/api'
import type { PriceRange } from '~/utils/price-range'
import { formatDay, formatMoney, type Currency } from '~/utils/br-format'
import { chartColorVar } from '~/utils/chart-colors'
import { formatNumber } from '~/utils/format'
import { alignIndicator, candleStep, chartTitle, PERIODS, priceNumber, toCandles, type Period } from '~/utils/price-chart'
import { rangeTitle, termAxisLabel, termLabel } from '~/utils/price-range'

/** Gráfico de preço com período, tabela com os mesmos dados e a chave do modo avançado. */
const props = defineProps<{
  market: Market
  symbol: string
  /** Código como aparece na tela. */
  code: string
  currency: Currency
  range: PriceRange | null
  indicators: ApiData<AssetIndicators>
}>()

const advanced = defineModel<boolean>('advanced', { required: true })

const { preferences, saveFailed } = usePreferences()
const { lines } = useChartLines()

const period = ref<Period>('1a')
const bars = useAssetBars(() => props.market, () => props.symbol, period)
// Ao trocar de período, o anterior segue na tela até o novo chegar, com o passo dele.
const drawnPeriod = ref<Period>('1a')
watch(() => [bars.data.value, bars.dimmed.value] as const, ([data, dimmed]) => {
  if (data && !dimmed) drawnPeriod.value = period.value
}, { immediate: true })

const step = computed(() => candleStep(drawnPeriod.value, advanced.value))
const candles = computed(() => toCandles(bars.data.value ?? [], step.value))
const chartLines = computed(() => {
  const history = props.indicators.data.value?.history
  if (!advanced.value || !history) return []
  return lines.value.map(line => ({ ...line, values: alignIndicator(candles.value, history, line.key) }))
})
const chartRange = computed(() => (props.range
  ? { lower: props.range.lower, upper: props.range.upper, title: rangeTitle(props.range), text: termAxisLabel(props.range.sessions, props.market) }
  : null))

const money = (value: number) => formatMoney(value, { currency: props.currency })

const label = computed(() => {
  const [first, final] = [candles.value[0], candles.value.at(-1)]
  if (!first || !final) return props.code
  const range = props.range ? `. ${rangeTitle(props.range)} em ${termLabel(props.range.sessions, props.market)}, de ${money(props.range.lower)} a ${money(props.range.upper)}` : ''
  return `${props.code}: preço de ${formatDay(first.date)} a ${formatDay(final.date)}, de ${money(first.close)} a ${money(final.close)}${range}`
})

const legend = computed(() => {
  const series = advanced.value
    ? chartLines.value.map((line) => {
        const value = line.values.findLast(item => item !== null)
        return { label: `${line.label}: ${line.key === 'rsi_14' ? (value == null ? 'Sem dado' : formatNumber(value, 0)) : priceNumber(value)}`, color: chartColorVar(line.color), band: false }
      })
    : [{ label: 'Preço', color: chartColorVar('line'), band: false }]
  return props.range ? [...series, { label: rangeTitle(props.range), color: chartColorVar('band'), band: true }] : series
})
const hollow = computed(() => preferences.value?.chart?.hollow_up_candles ?? true)
const candleNote = computed(() => {
  const unit = { day: 'um dia', week: 'uma semana', month: 'um mês' }[step.value]
  return `Cada vela é ${unit}. ${hollow.value ? 'Vazada subiu, cheia caiu.' : 'Verde subiu, vermelha caiu.'}`
})

const asTable = ref(false)
</script>

<template>
  <section class="ic-panel p-4 md:p-5">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <h2 class="ic-h2">
        {{ chartTitle(drawnPeriod, props.currency) }}
      </h2>
      <SegmentedControl
        v-model="period"
        :options="PERIODS"
        label="Período do gráfico"
      />
    </div>

    <DataState
      :source="bars"
      loading-label="Carregando os preços…"
      error-title="Não conseguimos carregar os preços"
      unavailable-title="Os preços ainda não estão disponíveis"
    >
      <template #skeleton>
        <USkeleton class="h-[260px] w-full md:h-[300px]" />
      </template>
      <template #missing>
        <p class="py-10 text-center text-toned">
          Não há preços neste período.
        </p>
      </template>
      <template #default>
        <div
          v-if="asTable"
          class="max-h-[360px] overflow-auto rounded-control border border-line"
          role="region"
          aria-label="Tabela de preços"
          tabindex="0"
        >
          <table class="ic-table">
            <thead class="sticky top-0">
              <tr>
                <th data-left>
                  Data
                </th>
                <template v-if="advanced">
                  <th>Abriu</th>
                  <th>Máxima</th>
                  <th>Mínima</th>
                  <th>Fechou</th>
                  <th
                    v-for="line in chartLines"
                    :key="line.key"
                  >
                    {{ line.label }}
                  </th>
                </template>
                <th v-else>
                  Preço
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="props.range">
                <td data-left>
                  {{ rangeTitle(props.range) }}, {{ termLabel(props.range.sessions, props.market) }}
                </td>
                <td :colspan="advanced ? 4 + chartLines.length : 1">
                  {{ money(props.range.lower) }} a {{ money(props.range.upper) }}
                </td>
              </tr>
              <tr
                v-for="(candle, i) in [...candles].reverse()"
                :key="candle.date"
              >
                <td data-left>
                  {{ formatDay(candle.date) }}
                </td>
                <template v-if="advanced">
                  <td>{{ priceNumber(candle.open) }}</td>
                  <td>{{ priceNumber(candle.high) }}</td>
                  <td>{{ priceNumber(candle.low) }}</td>
                  <td>{{ priceNumber(candle.close) }}</td>
                  <td
                    v-for="line in chartLines"
                    :key="line.key"
                  >
                    {{ priceNumber(line.values[candles.length - 1 - i]) }}
                  </td>
                </template>
                <td v-else>
                  {{ money(candle.close) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <template v-else>
          <AssetPriceChart
            :class="advanced ? 'h-[340px] md:h-[420px]' : 'h-[260px] md:h-[300px]'"
            :label="label"
            :candles="candles"
            :step="step"
            :currency="props.currency"
            :range="chartRange"
            :advanced="advanced"
            :hollow-up="hollow"
            :lines="chartLines"
          />
          <ul class="mt-3 flex flex-wrap gap-x-5 gap-y-1.5 text-sm text-toned">
            <li
              v-for="item in legend"
              :key="item.label"
              class="num inline-flex items-center gap-2"
            >
              <span
                class="size-3 rounded-[4px]"
                :class="item.band ? 'inset-ring-2 inset-ring-(--ic-range-edge)' : ''"
                :style="{ background: item.color }"
                aria-hidden="true"
              />
              {{ item.label }}
            </li>
          </ul>
          <p
            v-if="advanced"
            class="ic-meta mt-2"
          >
            {{ candleNote }}
          </p>
        </template>
      </template>
    </DataState>

    <div class="mt-2 flex flex-wrap items-center justify-between gap-x-4 max-md:flex-col max-md:items-start">
      <UButton
        v-if="bars.data.value"
        class="-ml-2.5"
        variant="ghost"
        :label="asTable ? 'Ver o gráfico' : 'Ver como tabela'"
        @click="asTable = !asTable"
      />
      <label class="ml-auto flex min-h-11 cursor-pointer items-center gap-2.5 text-[0.9375rem] font-medium max-md:ml-0">
        Modo avançado
        <USwitch
          v-model="advanced"
          aria-label="Modo avançado"
        />
      </label>
    </div>
    <p
      v-if="saveFailed"
      class="ic-field-error text-sm text-fall"
      role="alert"
    >
      Não conseguimos salvar sua escolha. Tente de novo.
    </p>
    <p class="ic-meta">
      Gráfico feito com
      <a
        href="https://www.tradingview.com/"
        target="_blank"
        rel="noopener"
        class="underline"
      >TradingView</a>
    </p>
  </section>
</template>
