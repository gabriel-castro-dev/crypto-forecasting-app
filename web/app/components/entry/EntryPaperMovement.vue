<script setup lang="ts">
import type { NewPaperMovement, Paper } from '~/types/portfolio'
import { dayOf } from '~/utils/br-format'
import { decimalsOf, parseBrNumber } from '~/utils/br-number'
import { emptyMovement, movementSchema, type MovementKind } from '~/utils/off-exchange-form'

/** Resgate, nova aplicação ou juros de um papel que já está na carteira. */
const props = defineProps<{ paper: Paper }>()

const KINDS: { value: MovementKind, label: string }[] = [
  { value: 'redemption', label: 'Resgate' },
  { value: 'application', label: 'Aplicação' },
  { value: 'interest', label: 'Juros' },
]
const PARTS = [{ value: 'all', label: 'Tudo' }, { value: 'some', label: 'Uma parte' }] as const

const api = useApi()
const today = dayOf(new Date())
const state = reactive(emptyMovement('redemption'))
const schema = computed(() => movementSchema(state, today))
const form = useTemplateRef('form')
const amountLabel = computed(() => ({ redemption: 'Valor resgatado, antes do imposto', application: 'Valor aplicado', interest: 'Valor recebido, antes do imposto' })[state.kind])

const { sending, unsure, refusal, send, retry } = useEntrySend((body: NewPaperMovement & { idempotency_key: string }, portfolio_id) =>
  api.post('/api/v1/portfolios/{portfolio_id}/fixed-income/{paper_id}/movements', { params: { path: { portfolio_id, paper_id: props.paper.id } }, body }))

function save() {
  const partial = state.kind === 'redemption' && state.part === 'some'
  return send({
    kind: state.kind,
    movement_date: state.date,
    amount: parseBrNumber(state.amount)!,
    quantity: partial ? parseBrNumber(state.quantity) : null,
  }, `${{ redemption: 'Resgate', application: 'Aplicação', interest: 'Juros' }[state.kind]} de ${props.paper.name}: salvo`)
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
    <h2 class="ic-h2-2">
      {{ props.paper.name }}
    </h2>
    <SegmentedControl
      v-model="state.kind"
      :options="KINDS"
      label="O que aconteceu"
      block
      :disabled="unsure"
      @update:model-value="form?.clear()"
    />
    <div class="grid grid-cols-2 items-end gap-3 md:gap-4">
      <UFormField
        name="amount"
        :label="amountLabel"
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
    <template v-if="state.kind === 'redemption'">
      <SegmentedControl
        v-model="state.part"
        :options="PARTS"
        label="Quanto foi resgatado"
        block
        :disabled="unsure"
      />
      <UFormField
        v-if="state.part === 'some'"
        name="quantity"
        label="Quantidade resgatada"
      >
        <UInput
          v-model="state.quantity"
          name="quantity"
          inputmode="decimal"
          autocomplete="off"
          class="w-full"
        />
        <template #help>
          Você tem <PersonalNumber
            :value="props.paper.quantity"
            :decimals="decimalsOf(props.paper.quantity)"
          /> deste papel.
        </template>
      </UFormField>
    </template>
    <EntryActions
      :unsure="unsure"
      :saving="sending"
      @retry="retry"
    />
  </UForm>
</template>
