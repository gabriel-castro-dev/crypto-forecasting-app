<script setup lang="ts">
import type { Performance, Period } from '~/types/portfolio'
import type { HoldingGroup } from '~/utils/holdings'
import { CLASS_LOOK } from '~/utils/asset-class'
import { formatDay } from '~/utils/br-format'
import { chartColorVar } from '~/utils/chart-colors'
import { comparisonSentence, periodTitle } from '~/utils/comparison'
import { formatPercent, toneOf } from '~/utils/format'
import { awaitingPricesText } from '~/utils/live-prices'
import { PERFORMANCE_SERIES, tableRows } from '~/utils/line-chart'

/**
 * Aba Desempenho. A comparação com CDI e Ibovespa mede só a bolsa, e os títulos dizem isso; "Quanto
 * cada tipo rendeu" é de tudo que a pessoa tem.
 */
const props = defineProps<{ groups: readonly HoldingGroup[] }>()

const period = ref<Period>('ytd')
const performance = usePortfolioPerformance(period)
const asTable = ref(false)
const hasExchange = computed(() => props.groups.some(group => group.assetClass !== 'fixed_income' && group.assetClass !== 'fund'))

const PERIODS: { value: Period, label: string }[] = [
  { value: '6m', label: '6 meses' },
  { value: 'ytd', label: String(new Date().getFullYear()) },
  { value: '12m', label: '12 meses' },
  { value: 'all', label: 'Tudo' },
]
/** Só com a Posição da B3, menos de 5 pregões ainda não dizem nada. */
const MIN_FROM_POSITION = 5

function tooShort(data: Performance): boolean {
  return data.points.length < (data.from_position_only ? MIN_FROM_POSITION : 2)
}

function title(data: Performance): string {
  const last = data.points.at(-1)
  if (tooShort(data) || !last || !data.start_date) return 'Rendimento da sua bolsa'
  const since = periodTitle(data.period, data.start_date)
  return `${since}, sua bolsa ${comparisonSentence({ portfolio: last.portfolio_pct, cdi: last.cdi_pct, ibov: last.ibov_pct })}`
}

function chartLabel(data: Performance): string {
  const last = data.points.at(-1)!
  const ibov = last.ibov_pct == null ? '' : `, Ibovespa ${formatPercent(last.ibov_pct, 1)}`
  return `Gráfico do rendimento até ${formatDay(last.date)}: sua bolsa ${formatPercent(last.portfolio_pct, 1)}, CDI ${formatPercent(last.cdi_pct, 1)}${ibov}. Use as setas para ver cada dia.`
}

const facts = (data: Performance) => [
  { label: 'Você aplicou', value: data.invested },
  { label: 'Vale hoje', value: data.market_value },
  { label: 'Resultado', value: Math.round((data.market_value - data.invested) * 100) / 100, sign: true },
  ...(data.realized_result ? [{ label: 'Resultado do que já vendeu', value: data.realized_result, sign: true }] : []),
  { label: 'Proventos recebidos', value: data.income_received, sign: true },
]
const toneClass = (value: number | null) => ({ up: 'text-rise', down: 'text-fall', flat: '' })[toneOf(value) ?? 'flat']
</script>

<template>
  <div class="grid grid-cols-[minmax(0,1fr)] gap-8 md:gap-11">
    <DataState
      v-if="hasExchange"
      :source="performance"
      loading-label="Carregando o desempenho…"
      error-title="Não conseguimos carregar o desempenho"
      unavailable-title="O desempenho ainda não está disponível"
    >
      <template #skeleton>
        <USkeleton class="mb-3 h-11 w-2/3" />
        <USkeleton class="h-[22.5rem] w-full" />
      </template>
      <template #default="{ data }">
        <div class="mb-4 flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
          <h2 class="ic-h2 max-w-[24em]">
            {{ title(data) }}
          </h2>
          <SegmentedControl
            v-model="period"
            :options="PERIODS"
            label="Período"
            class="max-md:w-full max-md:*:flex-1 max-md:*:px-2"
          />
        </div>

        <div class="grid grid-cols-[minmax(0,1fr)] gap-8 wide:grid-cols-[minmax(0,1fr)_23.125rem] wide:gap-14">
          <section>
            <template v-if="tooShort(data)">
              <p
                v-if="data.awaiting_prices?.length"
                class="max-w-[60ch] text-toned"
              >
                {{ awaitingPricesText(data.awaiting_prices) }}
              </p>
              <p
                v-else-if="data.from_position_only && data.start_date"
                class="max-w-[60ch] text-toned"
              >
                O rendimento começa a ser contado em {{ formatDay(data.start_date) }}. Para ver o passado,
                <NuxtLink
                  to="/carteira/importar"
                  class="ic-link"
                >envie também a Movimentação</NuxtLink>.
              </p>
              <p
                v-else
                class="max-w-[60ch] text-toned"
              >
                Ainda não há pregões suficientes para comparar{{ data.start_date ? `. O rendimento conta desde ${formatDay(data.start_date)}` : '' }}.
              </p>
            </template>
            <template v-else>
              <div
                v-if="asTable"
                class="max-h-[23.75rem] overflow-auto"
                tabindex="0"
                role="region"
                aria-label="Rendimento em tabela"
              >
                <table class="w-full text-right">
                  <thead class="sticky top-0 bg-surface text-sm text-toned">
                    <tr class="*:py-2 *:font-medium">
                      <th
                        scope="col"
                        class="text-left"
                      >
                        Data
                      </th>
                      <th
                        v-for="series in PERFORMANCE_SERIES"
                        :key="series.key"
                        scope="col"
                      >
                        {{ series.label }}
                      </th>
                    </tr>
                  </thead>
                  <tbody class="num">
                    <tr
                      v-for="row in tableRows(data.points)"
                      :key="row.date"
                      class="border-t border-line *:py-2"
                    >
                      <th
                        scope="row"
                        class="text-left font-normal"
                      >
                        {{ formatDay(row.date) }}
                      </th>
                      <td
                        v-for="series in PERFORMANCE_SERIES"
                        :key="series.key"
                      >
                        {{ row[series.key] == null ? 'Sem dado' : formatPercent(row[series.key], 1) }}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <template v-else>
                <ul class="mb-3 flex flex-wrap items-center gap-x-5 gap-y-1">
                  <li
                    v-for="series in PERFORMANCE_SERIES.filter(item => data.points.some(point => point[item.key] != null))"
                    :key="series.key"
                    class="flex items-center gap-2"
                  >
                    <svg
                      width="18"
                      height="4"
                      aria-hidden="true"
                    ><line
                      x1="0"
                      x2="18"
                      y1="2"
                      y2="2"
                      :stroke="chartColorVar(series.color)"
                      :stroke-width="series.width"
                      :stroke-dasharray="series.dash ? '7 4' : undefined"
                    /></svg>
                    {{ series.label }}
                    <HelpTip
                      v-if="series.key === 'cdi_pct'"
                      term="CDI"
                      text="CDI é a referência da renda fixa."
                    />
                  </li>
                </ul>
                <HoldingsPerformanceChart
                  :points="data.points"
                  :label="chartLabel(data)"
                />
              </template>
              <p class="ic-meta mt-3">
                Depósitos e retiradas não mudam a comparação. Renda fixa e fundos não entram nela.
                <button
                  type="button"
                  class="ic-link min-h-6 text-default"
                  @click="asTable = !asTable"
                >
                  {{ asTable ? 'Ver como gráfico' : 'Ver como tabela' }}
                </button>
              </p>
            </template>
          </section>

          <section>
            <h2 class="ic-h2-2 mb-2">
              Sua bolsa em reais, desde a compra
            </h2>
            <dl class="grid grid-cols-[minmax(0,1fr)_auto] [&>*]:border-t [&>*]:border-line [&>*]:py-2.5 [&>*:nth-child(-n+2)]:border-t-0 [&>dd]:text-right [&>dd]:font-semibold [&>dt]:pr-3 [&>dt]:text-toned">
              <template
                v-for="fact in facts(data)"
                :key="fact.label"
              >
                <dt>{{ fact.label }}</dt>
                <dd :class="fact.sign ? toneClass(fact.value) : ''">
                  <MoneyValue
                    :value="fact.value"
                    personal
                    :sign="fact.sign"
                    :decimals="2"
                  />
                </dd>
              </template>
              <dt class="border-t-2! border-(--ic-text)! text-[1.0625rem] font-bold text-default!">
                Rendeu ao todo
              </dt>
              <dd
                class="border-t-2! border-(--ic-text)! text-[1.0625rem] font-bold!"
                :class="toneClass(data.total_result)"
              >
                <MoneyValue
                  :value="data.total_result"
                  personal
                  sign
                  :decimals="2"
                />
              </dd>
            </dl>
            <p
              v-if="data.left_out.length"
              class="ic-meta mt-2.5"
            >
              Fora desta conta, por falta do preço de compra ou do preço atual: {{ data.left_out.join(', ') }}.
            </p>
          </section>
        </div>
      </template>
    </DataState>
    <p
      v-else
      class="max-w-[60ch] text-toned"
    >
      A comparação com o CDI e o Ibovespa mede só a bolsa, e você não tem papéis dela agora.
    </p>

    <section v-if="props.groups.length">
      <h2 class="ic-h2 mb-3">
        Quanto cada tipo rendeu
      </h2>
      <ul class="grid grid-cols-2 gap-x-6 gap-y-5 md:grid-cols-3 wide:grid-cols-6">
        <li
          v-for="group in props.groups"
          :key="group.assetClass"
        >
          <span
            class="inline-block rounded-option px-2 text-sm leading-[1.5625rem] font-semibold"
            :class="CLASS_LOOK[group.assetClass].fill"
          >{{ CLASS_LOOK[group.assetClass].plural }}</span>
          <span
            class="mt-2 block text-lg leading-[1.3] font-bold"
            :class="toneClass(group.result ?? null)"
          >
            <span
              v-if="group.result == null"
              class="font-semibold text-toned"
            >Sem dado</span>
            <MoneyValue
              v-else
              :value="group.result"
              :decimals="2"
              sign
              personal
            />
          </span>
          <span
            v-if="group.resultPct !== null"
            class="block text-sm text-toned"
          >{{ formatPercent(group.resultPct, 1) }}</span>
        </li>
      </ul>
      <p class="ic-meta mt-3.5">
        Desde a compra, sem contar proventos.
      </p>
    </section>
  </div>
</template>
