<script setup lang="ts">
import type { Risk, Summary } from '~/types/portfolio'
import { formatShare } from '~/utils/br-format'
import { chartColorVar } from '~/utils/chart-colors'
import { formatPercent } from '~/utils/format'
import { approximate, drawdownText, riskHeadline, sectorRows } from '~/utils/risk-text'
import type { TextPart } from '~/utils/text-parts'

/** Aba Risco: concentração e o que mexe com a carteira, sem julgamento. */
const props = defineProps<{ summary: Summary }>()
const risk = usePortfolioRisk()

interface Fact { title: string, value: string, detail: TextPart[], help?: string }

function facts(data: Risk): Fact[] {
  const list: Fact[] = []
  if (data.top_position) {
    const { symbol, weight_pct: weight } = data.top_position
    list.push({
      title: `Se ${symbol} cair 10%`,
      value: formatPercent(-weight / 10, 1),
      detail: ['Sua carteira perde perto de ', { money: approximate(props.summary.total * weight / 1000), decimals: 0 }, '.'],
    })
  }
  if (data.drop_if_ibov_minus_10_pct != null) {
    list.push({
      title: 'Se o Ibovespa cair 10%',
      value: formatPercent(data.drop_if_ibov_minus_10_pct, 0),
      detail: [`É quanto sua carteira costuma ${data.drop_if_ibov_minus_10_pct < 0 ? 'cair' : 'subir'} nessa hora, pelos últimos 12 meses.`],
      help: 'Estimativa pelos últimos 12 meses. Pode ser diferente na próxima queda.',
    })
  }
  if (data.daily_move_pct != null && data.daily_move_amount != null) {
    list.push({
      title: 'Em um dia comum',
      value: formatShare(data.daily_move_pct),
      detail: ['O valor sobe ou desce perto de ', { money: approximate(data.daily_move_amount), decimals: 0 }, '.'],
    })
  }
  if (data.drawdown) {
    list.push({
      title: 'Maior queda em 12 meses',
      value: formatPercent(data.drawdown.max_drawdown_pct, 1),
      detail: [drawdownText(data.drawdown)],
      help: 'Do ponto mais alto ao mais baixo no período.',
    })
  }
  return list
}
const isShort = (data: Risk) => data.drop_if_ibov_minus_10_pct == null || data.daily_move_pct == null
</script>

<template>
  <DataState
    :source="risk"
    loading-label="Carregando o risco…"
    error-title="Não conseguimos carregar o risco"
    unavailable-title="O risco ainda não está disponível"
  >
    <template #default="{ data }">
      <EmptyState
        v-if="!data.positions_count"
        icon="i-ph-hourglass-bold"
        title="Ainda não há preço para mostrar o risco"
        description="Ele aparece quando os preços chegarem, na manhã depois do próximo pregão."
      />
      <div
        v-else
        class="grid grid-cols-[minmax(0,1fr)] gap-7 md:gap-9"
      >
        <section>
          <h2 class="max-w-[46ch] text-xl leading-[1.35]">
            {{ riskHeadline(data).title }}
          </h2>
          <p
            v-if="riskHeadline(data).reference"
            class="mt-2 text-toned"
          >
            {{ riskHeadline(data).reference }}
          </p>
        </section>

        <div class="grid grid-cols-[minmax(0,1fr)] items-start gap-7 wide:grid-cols-[minmax(0,1.75fr)_minmax(0,1fr)] wide:gap-10">
          <section>
            <h2 class="ic-h2 mb-3">
              O que mexe com ela
            </h2>
            <dl class="ic-panel">
              <div
                v-for="fact in facts(data)"
                :key="fact.title"
                class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 border-t border-line px-4 py-3.5 first:border-t-0 md:px-5"
              >
                <dt class="font-semibold">
                  {{ fact.title }}
                  <HelpTip
                    v-if="fact.help"
                    :term="fact.title"
                    :text="fact.help"
                  />
                </dt>
                <dd class="num row-span-2 text-[1.375rem] font-semibold">
                  {{ fact.value }}
                </dd>
                <dd class="text-sm text-toned">
                  <PersonalText :parts="fact.detail" />
                </dd>
              </div>
            </dl>
            <p
              v-if="isShort(data)"
              class="ic-meta mt-2.5 max-w-[60ch]"
            >
              Seus ativos ainda têm menos de 60 pregões de preços. Com mais história, mostramos também quanto a carteira costuma oscilar.
            </p>
          </section>

          <section>
            <h2 class="ic-h2 mb-3">
              Peso por setor
            </h2>
            <dl class="ic-panel grid gap-2.5 p-4 text-[0.9375rem] md:p-5">
              <div
                v-for="row in sectorRows(data)"
                :key="row.label"
                class="grid grid-cols-[minmax(0,1.1fr)_minmax(0,1.6fr)_52px] items-center gap-3.5"
              >
                <dt class="min-w-0 hyphens-auto">
                  {{ row.label }}
                </dt>
                <dd aria-hidden="true">
                  <span
                    class="block h-3.5 min-w-0.5 rounded-r-[4px]"
                    :style="{ width: `${row.weight / (sectorRows(data)[0]?.weight || 1) * 100}%`, background: chartColorVar('line') }"
                  />
                </dd>
                <dd class="num text-right font-semibold">
                  {{ formatShare(row.weight) }}
                </dd>
              </div>
            </dl>
          </section>
        </div>
      </div>
    </template>
  </DataState>
</template>
