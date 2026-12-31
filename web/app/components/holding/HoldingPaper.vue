<script setup lang="ts">
import type { Paper } from '~/types/portfolio'
import { messageOf } from '~/utils/api-errors'
import { dayOf, daysBetween, formatShare } from '~/utils/br-format'
import { PAPER_MOVEMENTS, paperRate, paperTax, needsRate, rateText, termProgress } from '~/utils/fixed-income'
import { fullDay } from '~/utils/holdings'
import type { TextPart } from '~/utils/text-parts'
import type { HoldingEntry } from './HoldingEntries.vue'

/** Ficha de CDB, LCI, LCA, LIG, Tesouro e outros: quando vence, quanto rende e o imposto estimado. */
const props = defineProps<{ paper: Paper, weight: number | null }>()

const api = useApi()
const { ensure } = useRealPortfolio()
const portfolioChanged = usePortfolioChanged()
const history = usePortfolioPaperMovements()
const coming = usePortfolioComing()

const today = dayOf(new Date())
const movements = computed(() => (history.data.value ?? []).filter(row => row.code === props.paper.code))
const start = computed(() => {
  const first = movements.value.filter(row => row.kind === 'application').at(-1)?.movement_date
  return first ?? props.paper.issued_on ?? null
})
const rate = computed(() => paperRate(props.paper))
const tax = computed(() => paperTax(props.paper))

/** "Vence em 23 dias. Cerca de R$ 8.690 voltam para a sua conta, sem imposto de renda." */
const maturity = computed(() => {
  const due = props.paper.maturity_date
  if (!due) return null
  const days = daysBetween(today, due)
  if (props.paper.is_matured) return { title: `Venceu em ${fullDay(due)}.`, text: ['Se o dinheiro já voltou, lance o resgate.'] as TextPart[] }
  const title = days <= 60 ? `Vence em ${days} ${days === 1 ? 'dia' : 'dias'}.` : `Vence em ${fullDay(due)}.`
  const back = coming.data.value?.find(row => row.kind === 'maturity' && row.key === props.paper.code)
  // Sem taxa conhecida, a API manda o valor de hoje: não é o que vai cair na conta.
  if (back?.basis === 'current_value') return { title, text: ['Vale ', { money: back.amount }, ' hoje. Sem a taxa, não dá para estimar quanto volta.'] as TextPart[] }
  const text: TextPart[] = !back
    ? []
    : ['Cerca de ', { money: back.amount }, ` voltam para a sua conta, ${{ exempt: 'sem imposto de renda', deducted: 'já sem o imposto estimado', unknown: 'antes do imposto' }[back.tax]}.`]
  return { title, text }
})

const ORIGIN = { manual: 'Lançado por você', b3_movements: 'Movimentação da B3', b3_position: 'Posição da B3' } as const
const origin = computed(() => [...new Set(movements.value.map(row => ORIGIN[row.source]))].join(' e '))

const entries = computed<HoldingEntry[]>(() => movements.value.map(row => ({
  id: row.id,
  label: PAPER_MOVEMENTS[row.kind],
  date: row.movement_date,
  amount: row.amount ?? null,
  canDelete: true,
  warning: movements.value.length === 1
    ? `É o único lançamento: ${props.paper.name} sai da carteira.`
    : row.source === 'manual' ? undefined : 'Ele veio de um arquivo da B3. Se enviar o arquivo de novo, ele volta.',
})))

async function remove(id: string): Promise<string | null> {
  try {
    const portfolio_id = await ensure()
    // Sem nenhum lançamento, o papel ficaria guardado e invisível.
    if (movements.value.length === 1) {
      await api.delete('/api/v1/portfolios/{portfolio_id}/fixed-income/{paper_id}', { params: { path: { portfolio_id, paper_id: props.paper.id } } })
    } else {
      await api.delete('/api/v1/portfolios/{portfolio_id}/fixed-income/movements/{movement_id}', { params: { path: { portfolio_id, movement_id: id } } })
    }
    await portfolioChanged()
    return null
  } catch (error) {
    return messageOf(error)
  }
}
</script>

<template>
  <div class="grid gap-4 pb-3">
    <div
      v-if="maturity"
      class="grid grid-cols-[3.875rem_minmax(0,1fr)] gap-3.5 leading-[1.35]"
    >
      <ClassTile
        asset-class="fixed_income"
        :date="props.paper.maturity_date"
      />
      <p><b>{{ maturity.title }}</b> <PersonalText :parts="maturity.text" /></p>
    </div>
    <div v-if="start && props.paper.maturity_date && !props.paper.is_matured">
      <div
        class="h-3 overflow-hidden rounded-option bg-class-none"
        aria-hidden="true"
      >
        <div
          class="h-full bg-class-fixed-income"
          :style="{ width: `${termProgress(start, props.paper.maturity_date, today)}%` }"
        />
      </div>
      <p class="mt-1.5 flex justify-between gap-4 text-sm leading-[1.3] text-toned">
        <span>{{ fullDay(start) }}<br>você aplicou</span>
        <span class="text-right">{{ fullDay(props.paper.maturity_date) }}<br>vence</span>
      </p>
    </div>

    <p v-if="needsRate(props.paper)">
      Conta pelo valor aplicado até você informar a taxa.
    </p>
    <p v-else-if="props.paper.basis === 'cost'">
      {{ props.paper.cost_reason === 'index_not_available'
        ? 'Ainda não temos o índice deste papel. Por enquanto, ele conta pelo valor aplicado.'
        : 'Falta o CDI destes dias. Por enquanto, ele conta pelo valor aplicado.' }}
    </p>

    <dl class="ic-facts">
      <template v-if="props.paper.issuer">
        <dt>Emissor</dt>
        <dd>{{ props.paper.issuer }}</dd>
      </template>
      <dt>Você aplicou</dt>
      <dd>
        <MoneyValue
          :value="props.paper.invested"
          :decimals="2"
          personal
        />
      </dd>
      <HoldingResult
        v-if="props.paper.basis !== 'cost'"
        :result="props.paper.gain"
        :pct="props.paper.gain_pct"
      />
      <template v-if="rate">
        <dt>Rende</dt>
        <dd>
          {{ rateText(rate.indexer, rate.rate) }}
          <span class="block text-sm font-normal text-toned">{{ rate.calculated ? 'calculada pelo app' : 'informada por você' }}</span>
        </dd>
      </template>
      <template v-else-if="props.paper.basis === 'reported'">
        <dt>Rende</dt>
        <dd>
          Ainda sem taxa
          <span class="block text-sm font-normal text-toned">poucos dias para calcular</span>
        </dd>
      </template>
      <template v-if="!props.paper.maturity_date">
        <dt>Vencimento</dt>
        <dd>{{ props.paper.kind === 'treasury' ? 'Sem dado' : 'Não informado' }}</dd>
      </template>
      <template v-if="props.paper.basis !== 'cost'">
        <dt>{{ tax?.label ?? 'IR estimado' }}</dt>
        <dd>
          <template v-if="!tax">
            Não calculado
          </template>
          <template v-else-if="tax.exempt">
            Isento
          </template>
          <template v-else>
            <MoneyValue
              :value="tax.amount"
              :decimals="2"
              personal
            />
            <span class="block text-sm font-normal text-toned">resgatando hoje, sobram <MoneyValue
              :value="tax.net"
              :decimals="2"
              personal
            /></span>
          </template>
        </dd>
      </template>
      <template v-if="props.weight !== null">
        <dt>Peso na carteira</dt>
        <dd>{{ formatShare(props.weight) }}</dd>
      </template>
      <template v-if="origin">
        <dt>De onde veio</dt>
        <dd>{{ origin }}</dd>
      </template>
    </dl>
    <p
      v-if="props.paper.reported_quantity != null"
      class="ic-meta"
    >
      A quantidade não bate com a da B3. Pode faltar uma aplicação ou um resgate: envie um período maior da Movimentação.
    </p>
    <HoldingEntries
      :entries="entries"
      :remove="remove"
    />
  </div>
</template>
