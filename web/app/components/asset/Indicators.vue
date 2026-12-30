<script setup lang="ts">
import type { ApiData } from '~/composables/useApiData'
import type { AssetIndicators } from '~/types/api'
import { CHART_LINES } from '~/composables/useChartLines'
import { NO_DATA, formatShare } from '~/utils/br-format'
import { formatNumber, formatPercent } from '~/utils/format'
import { priceNumber } from '~/utils/price-chart'

/** Números do modo avançado e a escolha das linhas do gráfico. */
const props = defineProps<{ source: ApiData<AssetIndicators> }>()

const { shown, toggle } = useChartLines()
const { preferences, update } = usePreferences()

const orNone = (value: number | null | undefined, format: (known: number) => string) => (value == null ? NO_DATA : format(value))

const facts = computed(() => {
  const data = props.source.data.value
  if (!data) return []
  return [
    ['Volatilidade anual', orNone(data.volatility_pct, value => formatShare(value))],
    [`Beta contra ${data.beta_reference === 'IBOV' ? 'Ibovespa' : 'Bitcoin'}`, orNone(data.beta, value => formatNumber(value, 2))],
    ['Maior queda em 12 meses', orNone(data.max_drawdown_12m_pct, value => formatPercent(value, 1))],
    ['MACD', orNone(data.macd, priceNumber)],
    ['Sinal do MACD', orNone(data.macd_signal, priceNumber)],
    ['Média 200', orNone(data.sma_200, priceNumber)],
    ['Desvio da média 200', orNone(data.deviation_sma_200_pct, value => formatPercent(value, 1))],
    ['Volume contra média', orNone(data.volume_ratio, value => `${formatNumber(value, 1)}x`)],
  ]
})
</script>

<template>
  <section>
    <div class="mb-1 flex items-center justify-between gap-3">
      <h2 class="ic-h2">
        Indicadores
      </h2>
      <UPopover :ui="{ content: 'w-72 p-4' }">
        <UButton
          variant="ghost"
          icon="i-lucide-sliders-horizontal"
          label="Escolher"
          aria-label="Escolher o que aparece no gráfico"
        />
        <template #content>
          <p class="mb-1 font-semibold">
            No gráfico
          </p>
          <USwitch
            v-for="line in CHART_LINES"
            :key="line.key"
            :model-value="shown[line.key]"
            :label="line.label"
            @update:model-value="toggle(line.key, $event)"
          />
          <USwitch
            v-if="preferences"
            class="mt-1 border-t border-line pt-1"
            :model-value="!(preferences.chart?.hollow_up_candles ?? true)"
            label="Velas de alta preenchidas"
            @update:model-value="update({ chart: { ...preferences.chart, hollow_up_candles: !$event } })"
          />
        </template>
      </UPopover>
    </div>
    <DataState
      :source="props.source"
      loading-label="Carregando os indicadores…"
      error-title="Não conseguimos carregar os indicadores"
      unavailable-title="Os indicadores ainda não estão disponíveis"
    >
      <template #default>
        <dl class="ic-panel grid grid-cols-2 gap-x-4 gap-y-5 p-4 md:grid-cols-4 md:p-5">
          <div
            v-for="[name, value] in facts"
            :key="name"
            class="min-w-0"
          >
            <dt class="text-[0.8125rem] text-toned">
              {{ name }}
            </dt>
            <dd class="num text-lg font-semibold">
              {{ value }}
            </dd>
          </div>
        </dl>
      </template>
    </DataState>
  </section>
</template>
