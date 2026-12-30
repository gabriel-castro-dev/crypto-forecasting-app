<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import type { NewTransactionIn, Transaction } from '~/types/portfolio'
import { messageOf } from '~/utils/api-errors'
import { dayOf, formatDay } from '~/utils/br-format'
import { parseBrNumber, toInputNumber } from '~/utils/br-number'
import { transactionLabel } from '~/utils/portfolio'
import { emptyEntry, entryFrom, entrySchema, entryTotal, toTransaction, type EntryKind } from '~/utils/transaction-form'

/**
 * Lançar compra, venda ou "já tenho". A mesma tela corrige e exclui o que já foi lançado do ativo
 * escolhido. Pela URL chegam só mercado e código (`?market=b3&symbol=ITUB4`), nunca valores.
 */
const route = useRoute()
const api = useApi()
const toast = useToast()
const { find, ensure } = useRealPortfolio()
const portfolioChanged = usePortfolioChanged()

const KINDS: { value: EntryKind, label: string }[] = [
  { value: 'buy', label: 'Compra' },
  { value: 'sell', label: 'Venda' },
  { value: 'initial_position', label: 'Já tenho' },
]

const state = reactive(emptyEntry())
const today = dayOf(new Date())
const schema = computed(() => entrySchema(state.kind, today))
const total = computed(() => entryTotal(state))
const already = computed(() => state.kind === 'initial_position')
const showCosts = ref(false)

const form = useTemplateRef('form')
const saving = ref<'one' | 'another' | 'remove' | null>(null)
const { unsure, refusal, confirm, retry, startOver } = useSafeSend(async ({ idempotency_key, ...body }: Omit<NewTransactionIn, 'idempotency_key'> & { idempotency_key: string }) => {
  const id = await ensure()
  // Corrigir de novo com os mesmos dados não muda nada, então só o lançamento novo leva a chave.
  return editing.value
    ? api.put('/api/v1/portfolios/{portfolio_id}/transactions/{transaction_id}', { params: { path: { portfolio_id: id, transaction_id: editing.value.id } }, body })
    : api.post('/api/v1/portfolios/{portfolio_id}/transactions', { params: { path: { portfolio_id: id } }, body: { ...body, idempotency_key } })
})
const problem = ref<string | null>(null)
const saved = ref('')

const editing = shallowRef<Transaction | null>(null)
const title = computed(() => (editing.value ? 'Corrigir lançamento' : 'Lançar compra ou venda'))
useHead({ title })

// ---------- Ativo que veio pela URL ----------

const wanted = String(route.query.symbol ?? '').toUpperCase()
const isCrypto = route.query.market === 'crypto'
const loadingAsset = ref(false)
const assetNote = ref(isCrypto ? 'Por enquanto, a Carteira reúne só investimentos da B3.' : '')
onMounted(async () => {
  if (!/^[A-Z0-9]{1,20}$/.test(wanted) || isCrypto) return
  loadingAsset.value = true
  try {
    state.asset = await api.get('/api/v1/assets/{market}/{symbol}', { params: { path: { market: 'b3', symbol: wanted } } })
  } catch {
    assetNote.value = `Não conseguimos abrir ${wanted}. Escolha o ativo na lista.`
  } finally {
    loadingAsset.value = false
  }
})

// ---------- O que já foi lançado deste ativo ----------

const history = shallowRef<Transaction[]>([])
async function loadHistory() {
  const symbol = state.asset?.symbol
  if (!symbol) {
    history.value = []
    return
  }
  try {
    const id = await find()
    const rows = id ? await api.get('/api/v1/portfolios/{portfolio_id}/transactions', { params: { path: { portfolio_id: id }, query: { symbol } } }) : []
    if (state.asset?.symbol === symbol) history.value = rows
  } catch {
    // A lista é só um apoio: sem ela, lançar continua funcionando.
    if (state.asset?.symbol === symbol) history.value = []
  }
}
watch(() => state.asset?.symbol, () => {
  form.value?.clear('asset')
  void loadHistory()
})

function edit(row: Transaction) {
  if (!state.asset) return
  editing.value = row
  Object.assign(state, entryFrom(row, state.asset))
  showCosts.value = row.costs > 0
  problem.value = null
  saved.value = ''
  form.value?.clear()
  document.querySelector<HTMLElement>('main h1')?.focus()
}

function stopEditing() {
  editing.value = null
  const { asset } = state
  Object.assign(state, emptyEntry(), { asset })
  showCosts.value = false
}

// ---------- Gravar ----------

function stepQuantity(by: number) {
  state.quantity = toInputNumber(Math.max(0, (parseBrNumber(state.quantity) ?? 0) + by))
}

/** Qual botão foi usado: ao conferir, o destino continua o mesmo. */
let another = false

function save(event: FormSubmitEvent<unknown>) {
  another = (event.submitter as HTMLElement | null)?.dataset.another !== undefined
  return submit(() => confirm(toTransaction(state, editing.value !== null)))
}

async function submit(send: typeof retry) {
  saving.value = another ? 'another' : 'one'
  problem.value = null
  saved.value = ''
  const what = `${transactionLabel(state.kind)} de ${state.asset?.symbol}`
  try {
    if (!await send()) {
      problem.value = refusal.value
      return
    }
    await portfolioChanged()
    if (another) {
      startOver()
      saved.value = `${what} salva. Pode lançar o próximo.`
      Object.assign(state, { asset: null, quantity: '', price: '', costs: '' })
      // Os campos ficam bloqueados até o UForm terminar o envio.
      setTimeout(() => document.querySelector<HTMLElement>('#lancar-ativo input')?.focus())
      return
    }
    toast.add({
      title: `${what} salva`,
      duration: 6000,
      actions: state.kind === 'sell'
        ? [{ label: 'Ver vendas do mês', variant: 'ghost', to: { path: '/carteira/imposto', query: { mes: state.date.slice(0, 7) } } }]
        : undefined,
    })
    await navigateTo('/carteira')
  } finally {
    saving.value = null
  }
}

const removing = shallowRef<Transaction | null>(null)
const confirmOpen = computed({
  get: () => removing.value !== null,
  set: (open) => {
    if (!open) removing.value = null
  },
})

async function remove() {
  const row = removing.value
  if (!row) return
  saving.value = 'remove'
  problem.value = null
  try {
    const id = await ensure()
    await api.delete('/api/v1/portfolios/{portfolio_id}/transactions/{transaction_id}', { params: { path: { portfolio_id: id, transaction_id: row.id } } })
    saved.value = `${transactionLabel(row.kind)} de ${formatDay(row.trade_date)} excluída.`
    if (editing.value) stopEditing()
    await Promise.all([portfolioChanged(), loadHistory()])
  } catch (error) {
    problem.value = messageOf(error)
  } finally {
    saving.value = null
    removing.value = null
  }
}
</script>

<template>
  <div>
    <ScreenHeader
      :title="title"
      :back="{ label: 'Carteira', to: '/carteira' }"
    />

    <div class="grid max-w-[560px] grid-cols-[minmax(0,1fr)] gap-9">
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
          :message="unsure ? 'Não sabemos se foi salvo' : problem ? 'Não conseguimos salvar' : null"
          :hint="unsure ? 'Toque em Conferir. Se já estiver salvo, não lançamos de novo.' : problem"
        />
        <AppNotice
          v-if="saved"
          kind="done"
          :title="saved"
        />

        <SegmentedControl
          v-model="state.kind"
          :options="KINDS"
          label="O que aconteceu"
          block
          :disabled="unsure"
          @update:model-value="form?.clear()"
        />

        <UFormField
          id="lancar-ativo"
          name="asset"
          label="Ativo"
          :help="assetNote || undefined"
        >
          <AssetPicker
            v-model="state.asset"
            :disabled="loadingAsset || editing !== null || unsure"
          />
        </UFormField>

        <div class="grid grid-cols-2 items-start gap-3">
          <UFormField
            name="quantity"
            label="Quantidade"
          >
            <UInput
              v-model="state.quantity"
              name="quantity"
              inputmode="decimal"
              autocomplete="off"
              class="w-full"
              @keydown.up.prevent="stepQuantity(1)"
              @keydown.down.prevent="stepQuantity(-1)"
            />
          </UFormField>
          <UFormField
            name="price"
            :label="already ? 'Preço médio' : 'Preço por unidade'"
          >
            <UInput
              v-model="state.price"
              name="price"
              inputmode="decimal"
              autocomplete="off"
              class="w-full"
              :ui="{ leading: 'text-toned pointer-events-none', base: 'ps-11' }"
            >
              <template #leading>
                R$
              </template>
            </UInput>
          </UFormField>
        </div>
        <p
          v-if="already"
          class="ic-meta -mt-3"
        >
          É o que você tem hoje deste ativo, e substitui o que já foi lançado dele. Sem o preço médio, a carteira funciona, mas não mostra o resultado.
        </p>

        <UFormField
          v-if="!already"
          name="date"
          :label="state.kind === 'buy' ? 'Data da compra' : 'Data da venda'"
          :help="state.date === today ? 'Hoje. Troque se foi em outro dia.' : undefined"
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

        <template v-if="!already">
          <UFormField
            v-if="showCosts"
            name="costs"
            label="Taxas"
            help="Corretagem e taxas da B3, somadas. Estão na nota de corretagem."
          >
            <UInput
              v-model="state.costs"
              name="costs"
              inputmode="decimal"
              autocomplete="off"
              class="w-full"
              :ui="{ leading: 'text-toned pointer-events-none', base: 'ps-11' }"
            >
              <template #leading>
                R$
              </template>
            </UInput>
          </UFormField>
          <UButton
            v-else
            variant="ghost"
            icon="i-lucide-plus"
            class="-ml-2.5 justify-self-start"
            label="Incluir taxas"
            @click="showCosts = true"
          />
        </template>

        <p class="flex items-baseline justify-between gap-4 border-t border-line pt-4">
          <span class="text-toned">Total</span>
          <b class="text-xl">
            <MoneyValue
              v-if="total !== null"
              :value="total"
              :decimals="2"
            />
            <span
              v-else
              class="text-dimmed"
            >R$ 0,00</span>
          </b>
        </p>

        <div class="flex flex-wrap gap-3 max-md:*:flex-auto max-md:*:px-3">
          <UButton
            v-if="unsure"
            :loading="saving !== null"
            :label="saving ? 'Conferindo…' : 'Conferir'"
            @click="submit(retry)"
          />
          <UButton
            v-else
            type="submit"
            :loading="saving === 'one'"
            :disabled="saving !== null"
            :label="saving === 'one' ? 'Salvando…' : 'Salvar'"
          />
          <template v-if="editing && !unsure">
            <UButton
              color="neutral"
              variant="outline"
              :disabled="saving !== null"
              label="Cancelar"
              @click="stopEditing"
            />
            <UButton
              color="error"
              variant="outline"
              :disabled="saving !== null"
              label="Excluir"
              @click="removing = editing"
            />
          </template>
          <UButton
            v-else-if="!unsure"
            type="submit"
            data-another
            color="neutral"
            variant="outline"
            :loading="saving === 'another'"
            :disabled="saving !== null"
            :label="saving === 'another' ? 'Salvando…' : 'Salvar e incluir outro'"
          />
        </div>
      </UForm>

      <section v-if="history.length && state.asset && !unsure">
        <h2 class="ic-h2 mb-3">
          Já lançado de <span translate="no">{{ state.asset.symbol }}</span>
        </h2>
        <PortfolioEntries
          :rows="history"
          :editing="editing?.id ?? null"
          @edit="edit"
          @remove="removing = $event"
        />
      </section>
    </div>

    <UModal
      v-model:open="confirmOpen"
      title="Excluir este lançamento?"
      :description="removing?.source.startsWith('b3') ? 'Ele veio de um arquivo da B3. Se importar o arquivo de novo, ele volta.' : 'Sua carteira é recalculada sem ele.'"
    >
      <template #footer>
        <UButton
          color="error"
          variant="outline"
          :loading="saving === 'remove'"
          :label="saving === 'remove' ? 'Excluindo…' : 'Excluir'"
          @click="remove"
        />
        <UButton
          :disabled="saving !== null"
          label="Manter"
          @click="removing = null"
        />
      </template>
    </UModal>
  </div>
</template>
