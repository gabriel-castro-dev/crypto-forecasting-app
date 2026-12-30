<script setup lang="ts">
import type { InsightRow } from '~/utils/insights'
import { formatCompact, formatNumber, formatPercent } from '~/utils/format'
import { splitReading } from '~/utils/insights'
import { legacyTarget } from '~/utils/legacy-routes'
import { latestSnapshotAt } from '~/utils/tickers'

/**
 * Início provisório: a leitura do dia e os rankings de cripto da v3 no layout novo.
 * A fase 3 troca pelo resumo da carteira (Design.md, seções 2 e 8).
 */
const route = useRoute()
// Links muito antigos abriam o gráfico em `/?symbol=`.
if (route.query.symbol) await navigateTo(legacyTarget('/graficos', route.query), { replace: true })

useHead({ title: 'Início' })

const api = useApi()
const reading = useApiData('daily-reading', () => api.get('/api/v1/insights/daily-reading'))
const insights = useHomeInsights()
const forecasts = useForecasts()
const parts = computed(() => splitReading(reading.data.value?.text))
const updatedAt = computed(() => latestSnapshotAt(insights.tickers.data.value))

const fmtAtr = (row: InsightRow) => `${formatNumber(row.value, 1)}%`
const fmtVolume = (row: InsightRow) => `${formatCompact(row.value)} USDT`
const fmtGap = (row: InsightRow) => formatPercent(row.value, 1)
</script>

<template>
  <div>
    <ScreenHeader
      title="Início"
      hide-title
      search
    />

    <div class="grid grid-cols-[minmax(0,1fr)] gap-9">
      <DataState
        :source="reading"
        loading-label="Carregando a leitura do dia…"
        error-title="Não conseguimos carregar a leitura do dia"
        unavailable-title="A leitura do dia ainda não está disponível"
      >
        <template #default="{ data }">
          <p class="text-toned">
            Leitura do dia em cripto
          </p>
          <h2
            v-if="parts?.headline"
            class="mt-1 max-w-[40ch] text-2xl leading-[1.3]"
          >
            {{ parts.headline }}
          </h2>
          <p class="mt-3 max-w-[65ch] text-toned">
            {{ parts?.body }}
          </p>
          <p class="ic-meta mt-3 max-w-[65ch]">
            {{ data.disclaimer }}
          </p>
        </template>
      </DataState>

      <div class="grid gap-9 wide:grid-cols-3">
        <HomeMarketBand
          title="Maior oscilação"
          subtitle="Quanto o preço varia por dia, em média"
          :rows="insights.volatility.value"
          :status="insights.status.value"
          :format-value="fmtAtr"
          @retry="insights.refresh()"
        />
        <HomeMarketBand
          title="Previsão de 1 dia"
          subtitle="Diferença entre a previsão e o preço atual"
          :rows="forecasts.gap.value"
          :status="forecasts.status.value"
          :format-value="fmtGap"
          @retry="forecasts.refresh()"
        />
        <HomeMarketBand
          title="Mais negociados"
          subtitle="Volume em 24 horas"
          :rows="insights.volume.value"
          :status="insights.status.value"
          :format-value="fmtVolume"
          @retry="insights.refresh()"
        />
      </div>

      <div class="flex flex-wrap items-center justify-between gap-4">
        <DataDate :updated-at="updatedAt" />
        <UButton
          to="/descobrir"
          variant="ghost"
          label="Olhar o mercado"
        />
      </div>
    </div>
  </div>
</template>
