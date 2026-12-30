<script setup lang="ts">
import type { Executor, OrderPreview } from '~/types/orders'
import type { ApiError } from '~/utils/api-errors'
import { currencyOf, formatDay, formatShare, formatTime } from '~/utils/br-format'
import { formatUnits } from '~/utils/br-number'
import { orderAction, whenExecutes } from '~/utils/orders'

/** O resumo é a confirmação. Com "Ocultar valores", o botão primeiro mostra o total. */
const props = defineProps<{
  executor: Executor
  preview: OrderPreview | null
  /** O formulário mudou e o resumo novo está a caminho. */
  updating: boolean
  error: ApiError | null
  /** O que falta preencher. */
  missing: string | null
  sending: boolean
  unsure: boolean
  refusal: string | null
}>()
const emit = defineEmits<{ confirm: [], retry: [], reload: [] }>()
/** Os valores estão escondidos neste resumo. */
const concealed = defineModel<boolean>('concealed', { required: true })

const simulated = computed(() => props.executor === 'simulated')
const currency = computed(() => currencyOf(props.preview?.currency))
const limited = computed(() => props.preview?.order_type === 'limit')
const bound = computed(() => (props.preview?.side === 'buy' ? 'máximo' : 'mínimo'))
const refused = computed(() => props.refusal ?? props.preview?.refusal ?? null)

const referenceAt = computed(() => {
  const preview = props.preview
  if (preview?.reference_at) return `${formatDay(preview.reference_at)}, ${formatTime(preview.reference_at)}`
  return preview?.reference_date ? formatDay(preview.reference_date) : ''
})

const footnote = computed(() => {
  const preview = props.preview
  if (!simulated.value) return 'Nada é enviado à corretora. Você executa no app dela.'
  if (!preview?.executes_at) return 'Nada é enviado à corretora.'
  const when = whenExecutes(preview.market, preview.executes_at)
  if (limited.value) return `Vale a partir ${preview.market === 'b3' ? when.replace(/^na/, 'da') : `de ${when.replace(/^em /, '')}`}, até ${formatDay(preview.valid_until)}.`
  return `Executa ${when}.${preview.market === 'crypto' ? ' Cripto negocia todos os dias.' : ''}`
})
const costHelp = computed(() => {
  const preview = props.preview
  if (!preview) return ''
  const base = `Cerca de ${formatShare(preview.cost_pct, 2)} do valor, sem corretagem.`
  return simulated.value ? `${base} Para mudar, abra Ordens, Simulação.` : `${base} Confira o que a sua corretora cobra.`
})
const show = computed(() => props.preview !== null && !props.error)
</script>

<template>
  <section
    :class="simulated ? 'ic-sim' : 'ic-panel'"
    class="p-5"
    aria-labelledby="resumo-da-ordem"
    :aria-busy="props.updating || props.sending"
  >
    <div class="mb-3 flex items-center justify-between gap-3">
      <h2
        id="resumo-da-ordem"
        class="ic-h2"
      >
        Resumo
      </h2>
      <SimulatedTag v-if="simulated" />
    </div>

    <p
      v-if="props.missing"
      class="text-toned"
    >
      {{ props.missing }}
    </p>

    <template v-else-if="props.error && !props.updating">
      <template v-if="props.error.kind === 'unavailable'">
        <p class="font-semibold">
          Ordens ainda não estão disponíveis
        </p>
        <p class="mt-1 text-toned">
          Estamos preparando esta parte. O resto do app funciona normalmente.
        </p>
      </template>
      <div
        v-else
        role="alert"
      >
        <p>{{ props.error.message }}</p>
        <UButton
          v-if="props.error.kind !== 'client'"
          class="mt-3"
          icon="i-lucide-refresh-cw"
          label="Tentar de novo"
          @click="emit('reload')"
        />
      </div>
    </template>

    <div
      v-else-if="show && props.preview"
      class="transition-opacity duration-160"
      :class="props.updating ? 'opacity-60' : ''"
    >
      <p class="mb-1 text-lg font-semibold">
        {{ orderAction(props.preview) }} <span translate="no">{{ props.preview.symbol }}</span>
      </p>
      <OrderFacts>
        <OrderFact :label="limited ? `Preço ${bound}` : 'Preço de referência'">
          <MoneyValue
            :value="limited ? props.preview.limit_price : props.preview.reference_price"
            :currency="currency"
          />
          <span
            v-if="!limited"
            class="ic-meta ml-1 font-normal"
          >{{ referenceAt }}</span>
        </OrderFact>
        <OrderFact label="Custos estimados">
          <template #help>
            <HelpTip
              term="custos estimados"
              :text="costHelp"
            />
          </template>
          <MoneyValue
            :value="props.preview.estimated_costs"
            :currency="currency"
            :decimals="2"
          />
        </OrderFact>
        <OrderFact
          :label="`Total ${limited ? bound : 'aproximado'}`"
          strong
        >
          <MoneyValue
            :value="props.preview.total"
            :currency="currency"
            :decimals="2"
            :personal="concealed"
          />
        </OrderFact>
        <OrderFact
          v-if="simulated && props.preview.balance_after != null && !refused"
          label="Saldo simulado depois"
        >
          <MoneyValue
            :value="props.preview.balance_after"
            :currency="currency"
            :decimals="2"
            :personal="concealed"
          />
        </OrderFact>
        <OrderFact
          v-if="!simulated && props.preview.weight_before_pct != null && props.preview.weight_after_pct != null"
          :label="`${props.preview.symbol} na sua carteira`"
        >
          de {{ formatShare(props.preview.weight_before_pct) }} para {{ formatShare(props.preview.weight_after_pct) }}
        </OrderFact>
      </OrderFacts>

      <p
        v-if="simulated && props.preview.weight_before_pct != null && props.preview.weight_after_pct != null"
        class="border-t border-line pt-3 text-[0.9375rem] text-toned"
      >
        Se fosse de verdade, <span translate="no">{{ props.preview.symbol }}</span> iria de {{ formatShare(props.preview.weight_before_pct) }} para {{ formatShare(props.preview.weight_after_pct) }} da sua carteira.
      </p>
      <p
        v-if="!simulated && props.preview.lot_kind === 'mixed'"
        class="border-t border-line pt-3 text-[0.9375rem] text-toned"
      >
        Na corretora são duas ordens: <template
          v-for="(lot, i) in props.preview.broker_lots"
          :key="lot.symbol"
        >
          {{ i ? ' e ' : '' }}{{ formatUnits(lot.quantity) }} em <b translate="no">{{ lot.symbol }}</b>
        </template>.
      </p>
      <p
        v-else-if="!simulated && props.preview.lot_kind === 'fractional'"
        class="border-t border-line pt-3 text-[0.9375rem] text-toned"
      >
        Vai pelo mercado fracionário. O código na corretora é <b translate="no">{{ props.preview.broker_symbol }}</b>.
      </p>

      <div class="mt-3.5 grid gap-2.5">
        <div
          v-if="props.unsure"
          role="alert"
        >
          <p class="font-semibold">
            Não sabemos se a ordem foi salva
          </p>
          <p class="mt-1 text-[0.9375rem] text-toned">
            Toque em Conferir. Se ela já estiver salva, abrimos a mesma, sem criar outra.
          </p>
        </div>
        <p
          v-else-if="refused && !props.updating"
          class="ic-field-error text-[0.9375rem] text-fall"
          role="alert"
        >
          <span>{{ concealed ? 'Esta ordem não pode ser confirmada assim. Mostre os valores para ver o motivo.' : refused }}</span>
        </p>

        <UButton
          v-if="props.unsure"
          block
          :loading="props.sending"
          :label="props.sending ? 'Conferindo…' : 'Conferir'"
          @click="emit('retry')"
        />
        <UButton
          v-else-if="concealed"
          block
          icon="i-lucide-eye"
          label="Mostrar valores"
          @click="concealed = false"
        />
        <UButton
          v-else
          block
          :loading="props.sending"
          :disabled="props.updating || !!props.preview.refusal"
          :label="props.sending ? 'Enviando…' : simulated ? 'Confirmar simulação' : 'Preparar ordem'"
          @click="emit('confirm')"
        />
        <p class="ic-meta">
          {{ footnote }}
        </p>
      </div>
    </div>

    <div
      v-else
      role="status"
    >
      <span class="sr-only">Calculando o resumo…</span>
      <div class="grid gap-4 py-1">
        <USkeleton class="h-5 w-1/2" />
        <USkeleton class="h-4 w-full" />
        <USkeleton class="h-4 w-full" />
        <USkeleton class="h-11 w-full" />
      </div>
    </div>
  </section>
</template>
