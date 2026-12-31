<script setup lang="ts">
import type { NewPaper, PaperKind } from '~/types/portfolio'
import { dayOf } from '~/utils/br-format'
import { parseBrNumber } from '~/utils/br-number'
import { INDEXERS, PAPER_KINDS } from '~/utils/fixed-income'
import { INDEXER_CHOICES, rateTerms } from '~/utils/paper-form'
import { emptyPaper, paperSchema } from '~/utils/off-exchange-form'

/** Papel de renda fixa novo, com a primeira aplicação. A taxa pode ficar para depois. */
const api = useApi()
const today = dayOf(new Date())
const state = reactive(emptyPaper())
const schema = paperSchema(today)
const form = useTemplateRef('form')
const kinds = (Object.keys(PAPER_KINDS) as PaperKind[]).map(value => ({ value, label: PAPER_KINDS[value] }))
const isBond = computed(() => state.kind === 'treasury')

const { sending, unsure, refusal, send, retry } = useEntrySend((body: NewPaper & { idempotency_key: string }, portfolio_id) =>
  api.post('/api/v1/portfolios/{portfolio_id}/fixed-income', { params: { path: { portfolio_id } }, body }))

function toBody(): NewPaper {
  return {
    kind: state.kind,
    code: isBond.value ? state.bond.trim() : null,
    issuer: isBond.value ? null : state.issuer.trim(),
    amount: parseBrNumber(state.amount)!,
    applied_on: state.date,
    maturity_date: state.maturity || null,
    ...rateTerms(state),
  }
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
    @submit="send(toBody(), 'Papel salvo')"
    @error="focusFirstError"
  >
    <AuthAlert
      :message="unsure ? 'Não sabemos se foi salvo' : refusal ? 'Não conseguimos salvar' : null"
      :hint="unsure ? 'Toque em Conferir. Se já estiver salvo, não lançamos de novo.' : refusal"
    />
    <div class="grid gap-x-4 gap-y-5 md:grid-cols-[11.25rem_minmax(0,1fr)]">
      <UFormField
        name="kind"
        label="Tipo"
      >
        <USelect
          v-model="state.kind"
          :items="kinds"
          class="w-full"
          @update:model-value="form?.clear()"
        />
      </UFormField>
      <UFormField
        v-if="isBond"
        name="bond"
        label="Nome do título"
        help="Igual ao do Tesouro Direto, com o ano."
      >
        <UInput
          v-model="state.bond"
          name="bond"
          placeholder="Tesouro Selic 2029"
          autocomplete="off"
          maxlength="60"
          class="w-full"
        />
      </UFormField>
      <UFormField
        v-else
        name="issuer"
        label="Banco ou empresa"
      >
        <UInput
          v-model="state.issuer"
          name="issuer"
          autocomplete="off"
          maxlength="120"
          class="w-full"
        />
      </UFormField>
    </div>
    <div class="grid grid-cols-2 items-start gap-3 md:gap-4">
      <UFormField
        name="amount"
        label="Valor aplicado"
      >
        <EntryMoneyInput
          v-model="state.amount"
          name="amount"
        />
      </UFormField>
      <UFormField
        name="date"
        label="Data da aplicação"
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
    <UFormField
      name="maturity"
      label="Vencimento (se souber)"
      class="md:w-1/2 md:pr-2"
    >
      <UInput
        v-model="state.maturity"
        name="maturity"
        type="date"
        max="2100-12-31"
        class="w-full"
      />
    </UFormField>
    <div class="grid gap-x-4 gap-y-3 md:grid-cols-2">
      <UFormField
        name="indexer"
        label="Como rende"
      >
        <USelect
          v-model="state.indexer"
          :items="INDEXER_CHOICES.map(value => ({ value, label: INDEXERS[value].label }))"
          class="w-full"
          @update:model-value="form?.clear('rate')"
        />
      </UFormField>
      <UFormField
        name="rate"
        label="Quanto (se souber)"
        help="Sem a taxa, o papel conta pelo valor aplicado."
      >
        <UInput
          v-model="state.rate"
          name="rate"
          inputmode="decimal"
          autocomplete="off"
          class="w-full"
          :ui="{ trailing: 'text-toned pointer-events-none', base: 'pe-28' }"
        >
          <template #trailing>
            {{ INDEXERS[state.indexer].unit }}
          </template>
        </UInput>
      </UFormField>
    </div>
    <EntryActions
      :unsure="unsure"
      :saving="sending"
      @retry="retry"
    />
  </UForm>
</template>
