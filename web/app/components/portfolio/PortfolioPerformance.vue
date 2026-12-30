<script setup lang="ts">
import type { Performance, Period } from '~/types/portfolio'
import { formatDay } from '~/utils/br-format'
import { comparisonSentence, periodTitle } from '~/utils/comparison'
import { formatPercent, toneOf } from '~/utils/format'
import { awaitingPricesText } from '~/utils/live-prices'
import { tableRows } from '~/utils/line-chart'

/** Aba Desempenho: rendimento contra CDI e Ibovespa, e o resultado em reais. */
const period = ref<Period>('ytd')
const performance = usePortfolioPerformance(period)
const asTable = ref(false)

const PERIODS: { value: Period, label: string }[] = [
  { value: '6m', label: '6M' },
  { value: 'ytd', label: String(new Date().getFullYear()) },
  { value: '12m', label: '12M' },
  { value: 'all', label: 'Tudo' },
]
/** Só com a Posição da B3, menos de 5 pregões ainda não dizem nada. */
const MIN_FROM_POSITION = 5

function tooShort(data: Performance): boolean {
  return data.points.length < (data.from_position_only ? MIN_FROM_POSITION : 2)
}

function title(data: Performance): string {
  const last = data.points.at(-1)
  if (tooShort(data) || !last || !data.start_date) return 'Rendimento da carteira'
  const since = periodTitle(data.period, data.start_date)
  return `${since} sua carteira ${comparisonSentence({ portfolio: last.portfolio_pct, cdi: last.cdi_pct, ibov: last.ibov_pct })}`
}

function chartLabel(data: Performance): string {
  const last = data.points.at(-1)!
  const ibov = last.ibov_pct == null ? '' : `, Ibovespa ${formatPercent(last.ibov_pct, 1)}`
  return `Gráfico do rendimento até ${formatDay(last.date)}: sua carteira ${formatPercent(last.portfolio_pct, 1)}, CDI ${formatPercent(last.cdi_pct, 1)}${ibov}. Use as setas para ver cada dia.`
}

const facts = (data: Performance) => [
  { label: 'Você investiu', value: data.invested },
  { label: 'Vale hoje', value: data.market_value },
  ...(data.realized_result ? [{ label: 'Resultado do que já vendeu', value: data.realized_result, sign: true }] : []),
  { label: 'Recebeu em proventos', value: data.income_received },
  { label: 'Resultado total', value: data.total_result, sign: true, tone: toneOf(data.total_result) },
]
</script>

<template>
  <DataState
    :source="performance"
    loading-label="Carregando o desempenho…"
    error-title="Não conseguimos carregar o desempenho"
    unavailable-title="O desempenho ainda não está disponível"
  >
    <template #skeleton>
      <USkeleton class="mb-3 h-11 w-2/3" />
      <USkeleton class="h-[400px] w-full" />
    </template>
    <template #default="{ data }">
      <div class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9">
        <section>
          <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
            <h2 class="ic-h2 max-w-[44ch]">
              {{ title(data) }}
            </h2>
            <SegmentedControl
              v-model="period"
              :options="PERIODS"
              label="Período"
            />
          </div>

          <div class="ic-panel p-4 md:p-5">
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
                >importe também a Movimentação</NuxtLink>.
              </p>
              <p
                v-else
                class="max-w-[60ch] text-toned"
              >
                Ainda não há pregões suficientes para comparar<template v-if="data.start_date">
                  . O rendimento conta desde {{ formatDay(data.start_date) }}
                </template>.
              </p>
            </template>
            <template v-else>
              <div
                v-if="asTable"
                class="max-h-[340px] overflow-auto"
                tabindex="0"
                role="region"
                aria-label="Rendimento em tabela"
              >
                <table class="w-full text-right text-[0.9375rem]">
                  <thead class="sticky top-0 bg-surface text-[0.8125rem] text-toned">
                    <tr class="*:py-2 *:font-medium">
                      <th
                        scope="col"
                        class="text-left"
                      >
                        Data
                      </th>
                      <th scope="col">
                        Sua carteira
                      </th>
                      <th scope="col">
                        CDI
                      </th>
                      <th scope="col">
                        Ibovespa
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
                      <td>{{ formatPercent(row.portfolio_pct, 1) }}</td>
                      <td>{{ formatPercent(row.cdi_pct, 1) }}</td>
                      <td>{{ row.ibov_pct == null ? 'Sem dado' : formatPercent(row.ibov_pct, 1) }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <PortfolioPerformanceChart
                v-else
                :points="data.points"
                :label="chartLabel(data)"
              />
              <div class="mt-2 flex flex-wrap items-center justify-between gap-x-4">
                <UButton
                  variant="ghost"
                  class="-ml-2.5"
                  :label="asTable ? 'Ver como gráfico' : 'Ver como tabela'"
                  @click="asTable = !asTable"
                />
                <p class="ic-meta">
                  Depósitos e retiradas não mudam a comparação.
                </p>
              </div>
            </template>
          </div>
        </section>

        <section>
          <h2 class="ic-h2 mb-3">
            Em reais, desde o começo
          </h2>
          <dl class="ic-panel grid grid-cols-2 gap-x-4 gap-y-5 p-4 md:auto-cols-fr md:p-5 wide:grid-flow-col wide:grid-cols-none">
            <div
              v-for="fact in facts(data)"
              :key="fact.label"
            >
              <dt class="ic-meta text-toned!">
                {{ fact.label }}
              </dt>
              <dd
                class="text-[1.0625rem] font-semibold"
                :class="{ 'text-rise': fact.tone === 'up', 'text-fall': fact.tone === 'down' }"
              >
                <MoneyValue
                  :value="fact.value"
                  personal
                  :sign="fact.sign"
                  :decimals="2"
                />
              </dd>
            </div>
          </dl>
          <p
            v-if="data.left_out.length"
            class="ic-meta mt-2.5 max-w-[70ch]"
          >
            Fora desta conta, por falta do preço de compra ou do preço atual: {{ data.left_out.join(', ') }}.
          </p>
        </section>
      </div>
    </template>
  </DataState>
</template>
