<script setup lang="ts">
import type { OrderDetail } from '~/types/orders'
import { messageOf, unwrapApiError } from '~/utils/api-errors'
import { dayOf, formatDay } from '~/utils/br-format'
import { executedFrom, executedSchema, possibleDuplicate, toExecuted } from '~/utils/executed-form'
import { orderNoun } from '~/utils/orders'

/** Como a ordem foi executada na corretora. Só daqui a carteira real muda. */
const props = defineProps<{ order: OrderDetail }>()
const api = useApi()
const { data: cached } = useNuxtData<OrderDetail>(`order:${props.order.id}`)

const state = reactive(executedFrom(props.order))
const schema = executedSchema(props.order)
const [first, today] = [dayOf(props.order.confirmed_at), dayOf(new Date())]
const split = props.order.broker_lots.length > 1
const showCosts = ref(false)
const form = useTemplateRef('form')
const saving = ref(false)
const portfolioChanged = usePortfolioChanged()
const problem = ref<{ title: string, text: string } | null>(null)

const { busy, problem: refused, notExecuted } = useOrderActions(() => navigateTo('/ordens?tipo=corretora'))

/** Data do negócio igual que a B3 já trouxe: só a pessoa sabe se é o mesmo. */
const similar = ref<string | null>(null)
const question = useTemplateRef<HTMLElement>('question')
function sameTrade() {
  state.date = similar.value!
  void save()
}

async function save(isAnotherTrade = false) {
  if (saving.value) return
  saving.value = true
  problem.value = null
  try {
    // A tela da ordem usa a mesma chave: sem isto, abriria com o estado de antes.
    cached.value = await api.post('/api/v1/orders/{order_id}/executed', { params: { path: { order_id: props.order.id } }, body: { ...toExecuted(state), ...(isAnotherTrade ? { is_another_trade: true } : {}) } })
    await portfolioChanged()
    await navigateTo(`/ordens/${props.order.id}?feito=1`, { replace: true })
  } catch (error) {
    similar.value = possibleDuplicate(error)
    if (similar.value) {
      await nextTick()
      question.value?.focus()
      return
    }
    const kind = unwrapApiError(error)?.kind
    problem.value = kind === 'network' || kind === 'server'
      ? { title: 'Não sabemos se foi salvo', text: 'Toque de novo em Atualizar carteira, sem mudar os dados. A mesma ordem nunca é lançada duas vezes.' }
      : { title: 'Não conseguimos salvar', text: messageOf(error) }
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <UForm
    ref="form"
    :schema="schema"
    :state="state"
    class="grid max-w-[35rem] big:max-w-[44rem] grid-cols-[minmax(0,1fr)] gap-5"
    novalidate
    :validate-on="[]"
    @input="similar = null; clearFieldError(form, $event)"
    @submit="save()"
    @error="focusFirstError"
  >
    <p class="text-toned">
      {{ orderNoun(props.order) }} <span translate="no">{{ props.order.symbol }}</span>. Confira na nota ou no app da corretora.
    </p>
    <AppNotice
      v-if="problem"
      kind="error"
      :title="problem.title"
      :description="problem.text"
    />
    <AppNotice
      v-else-if="refused"
      kind="error"
      title="Não conseguimos mudar a ordem"
      :description="refused"
    />

    <div class="grid grid-cols-2 items-start gap-3">
      <UFormField
        name="quantity"
        label="Quantidade"
        :help="split ? 'Some as duas ordens.' : undefined"
      >
        <UInput
          v-model="state.quantity"
          name="quantity"
          inputmode="numeric"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>
      <UFormField
        name="price"
        label="Preço por unidade"
        :help="props.order.limit_price != null ? 'Este é o seu limite. Troque pelo preço da nota.' : split ? 'Se os preços foram diferentes, use a média.' : undefined"
      >
        <UInput
          v-model="state.price"
          name="price"
          inputmode="decimal"
          autocomplete="off"
          class="w-full"
          :ui="{ leading: 'pointer-events-none text-toned', base: 'ps-11' }"
        >
          <template #leading>
            R$
          </template>
        </UInput>
      </UFormField>
    </div>
    <UFormField
      name="date"
      label="Data"
    >
      <UInput
        v-model="state.date"
        name="date"
        type="date"
        :min="first"
        :max="today"
        class="w-full"
      />
    </UFormField>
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
        :ui="{ leading: 'pointer-events-none text-toned', base: 'ps-11' }"
      >
        <template #leading>
          R$
        </template>
      </UInput>
    </UFormField>
    <div v-else>
      <UButton
        variant="ghost"
        icon="i-ph-plus-bold"
        class="-ml-2.5"
        label="Informar taxas"
        @click="showCosts = true"
      />
      <p class="ic-meta">
        Sem elas, usamos uma estimativa de 0,03%.
      </p>
    </div>

    <div
      v-if="similar"
      ref="question"
      role="alert"
      tabindex="-1"
      class="outline-none"
    >
      <AppNotice
        kind="next"
        icon="i-ph-question-bold"
        :title="`É o mesmo negócio de ${formatDay(similar)}?`"
      >
        Você já importou da B3 {{ props.order.side === 'buy' ? 'uma compra igual' : 'uma venda igual' }} de <span translate="no">{{ props.order.symbol }}</span>. Se for o mesmo, ele não entra de novo.
        <template #actions>
          <UButton
            :loading="saving"
            label="Sim, é o mesmo"
            @click="sameTrade"
          />
          <UButton
            variant="ghost"
            :disabled="saving"
            label="Foi outro negócio"
            @click="save(true)"
          />
        </template>
      </AppNotice>
    </div>
    <div
      v-else
      class="flex flex-wrap gap-3 max-md:*:flex-auto"
    >
      <UButton
        type="submit"
        :loading="saving"
        :disabled="busy !== null"
        :label="saving ? 'Salvando…' : 'Atualizar carteira'"
      />
      <UButton
        v-if="props.order.needs_answer"
        color="neutral"
        variant="outline"
        :loading="busy !== null"
        :disabled="saving"
        label="Não executei"
        @click="notExecuted(props.order.id)"
      />
    </div>
  </UForm>
</template>
