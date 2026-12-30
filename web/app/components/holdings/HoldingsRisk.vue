<script setup lang="ts">
import type { Risk, Summary } from '~/types/portfolio'
import { CLASS_LOOK, type WealthClass } from '~/utils/asset-class'
import { formatShare } from '~/utils/br-format'
import { formatPercent } from '~/utils/format'
import type { Holding, HoldingGroup } from '~/utils/holdings'
import { approximate, concentration, drawdownText, sectorRows } from '~/utils/risk-text'
import type { TextPart } from '~/utils/text-parts'

/** Aba Risco: concentração de tudo que a pessoa tem e o que mexe com a bolsa, sem julgamento. */
const props = defineProps<{ rows: readonly Holding[], groups: readonly HoldingGroup[], summary: Summary | null }>()
const risk = usePortfolioRisk()

const headline = computed(() => concentration(props.rows))
const types = computed(() => props.groups.flatMap(group => (group.weight == null ? [] : [{ label: CLASS_LOOK[group.assetClass].plural, weight: group.weight, fill: CLASS_LOOK[group.assetClass].fill }])))

interface Fact { code: string, assetClass?: WealthClass | null, title: string, value: string, detail: TextPart[], help?: string }

function facts(data: Risk): Fact[] {
  const list: Fact[] = []
  if (data.top_position && props.summary) {
    const { symbol, weight_pct: weight } = data.top_position
    list.push({
      code: symbol,
      assetClass: props.rows.find(row => row.key === symbol)?.assetClass,
      title: `Se ${symbol} cair 10%`,
      value: formatPercent(-weight / 10, 1),
      detail: ['Sua bolsa perde perto de ', { money: approximate(props.summary.total * weight / 1000), decimals: 0 }, '.'],
    })
  }
  if (data.drop_if_ibov_minus_10_pct != null) {
    list.push({
      code: 'Bolsa',
      title: 'Se o Ibovespa cair 10%',
      value: formatPercent(data.drop_if_ibov_minus_10_pct, 1),
      detail: [data.drop_if_ibov_minus_10_pct < 0
        ? 'É quanto ela costuma cair junto, pelos últimos 12 meses.'
        : 'Nos últimos 12 meses, ela costumou andar ao contrário dele.'],
      help: 'Estimativa pelos últimos 12 meses. Pode ser diferente na próxima queda.',
    })
  }
  if (data.daily_move_pct != null && data.daily_move_amount != null) {
    list.push({
      code: '1 dia',
      title: 'Em um dia comum',
      value: formatShare(data.daily_move_pct),
      detail: ['O valor sobe ou desce perto de ', { money: approximate(data.daily_move_amount), decimals: 0 }, '.'],
    })
  }
  if (data.drawdown) {
    list.push({
      code: '1 ano',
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
  <div class="grid grid-cols-[minmax(0,1fr)] gap-7">
    <section v-if="headline.title">
      <h2 class="ic-h2 max-w-[27em]">
        {{ headline.title }}
      </h2>
      <p
        v-if="headline.reference"
        class="mt-1.5 text-toned"
      >
        {{ headline.reference }}
      </p>
    </section>

    <div class="grid grid-cols-[minmax(0,1fr)] items-start gap-9 wide:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] wide:grid-rows-[auto_1fr] wide:gap-14">
      <section class="wide:order-1">
        <h2 class="ic-h2-2 mb-3">
          Peso por tipo
        </h2>
        <HoldingsWeightBars :rows="types" />
      </section>

      <DataState
        class="wide:row-span-2"
        :source="risk"
        loading-label="Carregando o risco…"
        error-title="Não conseguimos carregar o risco da sua bolsa"
        unavailable-title="O risco da sua bolsa ainda não está disponível"
      >
        <template #default="{ data }">
          <h2 class="ic-h2-2 mb-1">
            Risco da sua bolsa
          </h2>
          <p
            v-if="!data.positions_count"
            class="max-w-[60ch] text-toned"
          >
            {{ props.summary?.positions.length
              ? 'Ele aparece quando os preços chegarem, na manhã depois do próximo pregão.'
              : 'Você não tem papéis de bolsa agora. Renda fixa e fundos não entram nesta conta.' }}
          </p>
          <template v-else>
            <ul>
              <TileRow
                v-for="fact in facts(data)"
                :key="fact.title"
                :title="fact.title"
                :asset-class="fact.assetClass"
                :code="fact.code"
              >
                <PersonalText :parts="fact.detail" />
                <HelpTip
                  v-if="fact.help"
                  :term="fact.title"
                  :text="fact.help"
                />
                <template #end>
                  <div class="text-[1.0625rem] font-semibold max-md:max-w-[36vw]">
                    <span class="num text-[1.3125rem] font-bold">{{ fact.value }}</span>
                  </div>
                </template>
              </TileRow>
            </ul>
            <p class="ic-meta mt-2.5 max-w-[60ch]">
              As porcentagens são sobre a sua bolsa. Renda fixa e fundos não entram.
              <template v-if="isShort(data)">
                Seus papéis ainda têm menos de 60 pregões de preços. Com mais história, mostramos também quanto ela costuma oscilar.
              </template>
            </p>
          </template>
        </template>
      </DataState>

      <section
        v-if="risk.data.value && risk.data.value.sector_weights.length > 1"
        class="wide:order-2"
      >
        <h2 class="ic-h2-2 mb-3">
          Peso por setor, só na bolsa
        </h2>
        <HoldingsWeightBars :rows="sectorRows(risk.data.value)" />
      </section>
    </div>
  </div>
</template>
