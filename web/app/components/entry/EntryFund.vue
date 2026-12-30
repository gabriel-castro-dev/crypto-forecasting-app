<script setup lang="ts">
import type { Fund, NewFundMovement } from '~/types/portfolio'
import { dayOf } from '~/utils/br-format'
import { parseBrNumber } from '~/utils/br-number'
import { fundTitle } from '~/utils/funds'
import { fundSchema, type PickedFund } from '~/utils/off-exchange-form'

/** Aplicação ou resgate de fundo. As cotas vêm da CVM; até lá, vale o dinheiro aplicado. */
const props = defineProps<{
  /** Fundo que já está na carteira, quando a pessoa veio da ficha dele. */
  fund?: Fund | null
}>()

const KINDS = [{ value: 'application', label: 'Aplicação' }, { value: 'redemption', label: 'Resgate' }] as const

const api = useApi()
const today = dayOf(new Date())
const state = reactive({
  kind: (props.fund ? 'redemption' : 'application') as 'application' | 'redemption',
  // Fundo que a CVM ainda não tem segue pelo nome do extrato.
  fund: (props.fund ? { cnpj: props.fund.cnpj ?? '', name: props.fund.statement_name } : null) as PickedFund | null,
  amount: '',
  date: today,
})
const schema = fundSchema(today)
const form = useTemplateRef('form')

const { sending, unsure, refusal, send, retry } = useEntrySend((body: NewFundMovement & { idempotency_key: string }, portfolio_id) =>
  api.post('/api/v1/portfolios/{portfolio_id}/funds/movements', { params: { path: { portfolio_id } }, body }))

function save() {
  const { cnpj, name } = state.fund!
  return send({
    kind: state.kind,
    amount: parseBrNumber(state.amount)!,
    trade_date: state.date,
    ...(cnpj ? { cnpj } : {}),
    // O nome do extrato junta este lançamento aos que já vieram dele.
    ...(props.fund || !cnpj ? { fund_name: name } : {}),
  }, `${state.kind === 'application' ? 'Aplicação salva' : 'Resgate salvo'}`)
}
</script>

<template>
  <UForm
    ref="form"
    :schema="schema"
    :state="state"
    class="grid grid-cols-[minmax(0,1fr)] gap-5"
    novalidate
    :validate-on="[]"
    :disabled="unsure"
    @input="clearFieldError(form, $event)"
    @submit="save"
    @error="focusFirstError"
  >
    <AuthAlert
      :message="unsure ? 'Não sabemos se foi salvo' : refusal ? 'Não conseguimos salvar' : null"
      :hint="unsure ? 'Toque em Conferir. Se já estiver salvo, não lançamos de novo.' : refusal"
    />
    <SegmentedControl
      v-model="state.kind"
      :options="KINDS"
      label="O que aconteceu"
      block
      :disabled="unsure"
    />
    <h2
      v-if="props.fund"
      class="ic-h2-2"
    >
      {{ fundTitle(props.fund.statement_name) }}
    </h2>
    <UFormField
      v-else
      name="fund"
      label="Fundo"
    >
      <EntryFundPicker
        v-model="state.fund"
        :disabled="unsure"
        @update:model-value="form?.clear('fund')"
      />
    </UFormField>
    <div class="grid grid-cols-2 items-end gap-3 md:gap-4">
      <UFormField
        name="amount"
        :label="state.kind === 'application' ? 'Valor aplicado' : 'Valor resgatado, antes do imposto'"
      >
        <EntryMoneyInput
          v-model="state.amount"
          name="amount"
        />
      </UFormField>
      <UFormField
        name="date"
        label="Data"
      >
        <UInput
          v-model="state.date"
          name="date"
          type="date"
          min="1990-01-01"
          :max="today"
          class="w-full"
        />
      </UFormField>
    </div>
    <p class="ic-meta -mt-2">
      As cotas saem da CVM, um ou dois dias úteis depois. Até lá, conta o valor aplicado.
    </p>
    <EntryActions
      :unsure="unsure"
      :saving="sending"
      @retry="retry"
    />
  </UForm>
</template>
