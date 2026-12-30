<script setup lang="ts">
import type { Fund } from '~/types/portfolio'
import { messageOf } from '~/utils/api-errors'
import { formatDay, formatShare } from '~/utils/br-format'
import { decimalsOf } from '~/utils/br-number'
import { formatCnpj, fundTitle, needsAnswer } from '~/utils/funds'
import type { HoldingEntry } from './HoldingEntries.vue'

/** Ficha de fundo: cotas, valor da cota, imposto estimado e, se faltar, qual é o fundo. */
const props = defineProps<{ fund: Fund, weight: number | null }>()

const api = useApi()
const { ensure } = useRealPortfolio()
const portfolioChanged = usePortfolioChanged()

const taxes = computed(() => (props.fund.income_tax == null ? null : props.fund.income_tax + (props.fund.iof ?? 0)))
const LABEL = { application: 'Aplicação', redemption: 'Resgate', come_cotas: 'Imposto adiantado (come-cotas)' } as const
const entries = computed<HoldingEntry[]>(() => props.fund.movements.map(row => ({
  id: row.id, label: LABEL[row.kind], date: row.trade_date, amount: row.gross, canDelete: row.source === 'manual',
})))

const answering = ref(false)
const problem = ref<string | null>(null)
async function identify(cnpj: string | null) {
  if (!cnpj) return
  answering.value = true
  problem.value = null
  try {
    const portfolio_id = await ensure()
    await api.post('/api/v1/portfolios/{portfolio_id}/funds/identify', { params: { path: { portfolio_id } }, body: [{ fund_name: props.fund.statement_name, cnpj }] })
    await portfolioChanged()
  } catch (error) {
    problem.value = messageOf(error)
  } finally {
    answering.value = false
  }
}

async function remove(id: string): Promise<string | null> {
  try {
    const portfolio_id = await ensure()
    await api.delete('/api/v1/portfolios/{portfolio_id}/funds/movements/{movement_id}', { params: { path: { portfolio_id, movement_id: id } } })
    await portfolioChanged()
    return null
  } catch (error) {
    return messageOf(error)
  }
}
</script>

<template>
  <div class="grid gap-4 pb-3">
    <FundQuestion
      v-if="needsAnswer(props.fund)"
      :fund-name="props.fund.statement_name"
      :options="props.fund.candidates ?? []"
      :busy="answering"
      :problem="problem"
      confirm
      @answer="identify"
    />
    <p
      v-else-if="!props.fund.cnpj"
      class="text-toned"
    >
      Não achamos este fundo na CVM. Por enquanto, vale o valor do extrato.
    </p>
    <p v-if="props.fund.value_basis === 'cost'">
      O fundo ainda não publicou a cota da aplicação. Até lá, conta o valor aplicado.
    </p>

    <dl class="ic-facts">
      <template v-if="props.fund.units != null">
        <dt>Cotas</dt>
        <dd>
          <PersonalNumber
            :value="props.fund.units"
            :decimals="decimalsOf(props.fund.units)"
          />
        </dd>
      </template>
      <template v-if="props.fund.quota != null">
        <dt>Cota em {{ formatDay(props.fund.value_date) }}</dt>
        <dd>
          <MoneyValue
            :value="props.fund.quota"
            :decimals="Math.min(8, decimalsOf(props.fund.quota, 4))"
          />
          <span
            v-if="props.fund.quota_source"
            class="block text-sm font-normal text-toned"
          >{{ props.fund.quota_source === 'cvm' ? 'publicada na CVM' : 'do extrato do banco' }}</span>
        </dd>
      </template>
      <dt>Você aplicou</dt>
      <dd>
        <MoneyValue
          :value="props.fund.invested"
          :decimals="2"
          personal
        />
      </dd>
      <HoldingResult
        v-if="props.fund.value_basis !== 'cost'"
        :result="props.fund.result"
        :pct="props.fund.result_pct"
      />
      <dt>{{ props.fund.iof ? 'IR e IOF estimados' : 'IR estimado' }}</dt>
      <dd>
        <template v-if="props.fund.tax_rule === 'exempt'">
          Isento
        </template>
        <template v-else-if="taxes === null">
          Não calculado
        </template>
        <template v-else>
          <MoneyValue
            :value="taxes"
            :decimals="2"
            personal
          />
          <span
            v-if="props.fund.net != null"
            class="block text-sm font-normal text-toned"
          >resgatando hoje, sobram <MoneyValue
            :value="props.fund.net"
            :decimals="2"
            personal
          /></span>
        </template>
      </dd>
      <template v-if="props.weight !== null">
        <dt>Peso na carteira</dt>
        <dd>{{ formatShare(props.weight) }}</dd>
      </template>
      <template v-if="props.fund.cnpj">
        <dt>CNPJ</dt>
        <dd>{{ formatCnpj(props.fund.cnpj) }}</dd>
      </template>
    </dl>
    <p
      v-if="props.fund.cnpj && props.fund.name !== props.fund.statement_name"
      class="ic-meta"
    >
      Na CVM: {{ fundTitle(props.fund.name) }}.
    </p>
    <p
      v-if="props.fund.has_missing_history"
      class="ic-meta"
    >
      O extrato não chega à primeira aplicação, então não dá para saber o resultado.
      <NuxtLink
        to="/carteira/importar"
        class="ic-link"
      >Envie um período maior</NuxtLink>.
    </p>
    <HoldingEntries
      :entries="entries"
      :remove="remove"
    />
  </div>
</template>
