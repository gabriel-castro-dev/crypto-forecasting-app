<script setup lang="ts">
import type { Executor, OrderPreview, OrderType, Side } from '~/types/orders'
import { assetLabel } from '~/utils/asset-label'
import type { PickedAsset } from '~/utils/assets'
import { currencyOf, formatDay, formatMoney, formatTime, relativeDay } from '~/utils/br-format'
import { decimalsOf, parseBrNumber, toInputNumber } from '~/utils/br-number'
import type { OrderForm, OrderFormReading } from '~/utils/order-form'
import { validityRange } from '~/utils/order-form'
import { unitOf } from '~/utils/orders'

/** Campos da nova ordem. Os mesmos para simular e preparar: trocar o modo não apaga nada. */
const props = defineProps<{
  errors: OrderFormReading['errors']
  /** Resumo em dia, para o último preço e o que a pessoa tem. */
  preview: OrderPreview | null
  /** Último fechamento, para o limite não depender de o resumo já ter chegado. */
  lastClose: number | null
  loadingAsset: boolean
  assetNote: string
  disabled: boolean
}>()
const form = defineModel<OrderForm>({ required: true })
const emit = defineEmits<{
  pick: [asset: PickedAsset | null]
  /** A pessoa mexeu na quantidade: não sugerimos mais nenhuma. */
  sized: []
}>()

const EXECUTORS: { value: Executor, label: string }[] = [
  { value: 'simulated', label: 'Simular' },
  { value: 'prepared', label: 'Preparar para a corretora' },
]
const SIDES: { value: Side, label: string }[] = [
  { value: 'buy', label: 'Comprar' },
  { value: 'sell', label: 'Vender' },
]
const PRICES: { value: OrderType, label: string }[] = [
  { value: 'market', label: 'Preço do momento' },
  { value: 'limit', label: 'Definir um limite' },
]

const crypto = computed(() => form.value.asset?.market === 'crypto')
const simulated = computed(() => crypto.value || form.value.executor === 'simulated')
const unit = computed(() => unitOf(form.value.asset?.asset_class))
const symbol = computed(() => (crypto.value ? 'US$' : 'R$'))
const validity = validityRange()

// O último preço não muda com o formulário: fica na tela enquanto o resumo é refeito.
const quoted = shallowRef<OrderPreview | null>(null)
watch(() => [props.preview, form.value.asset?.symbol] as const, ([preview, wanted]) => {
  if (preview?.symbol === wanted) quoted.value = preview
  else if (quoted.value?.symbol !== wanted) quoted.value = null
}, { immediate: true })
const lastPrice = computed(() => {
  if (quoted.value?.reference_price == null) return ''
  const { reference_price, reference_at, reference_date, currency } = quoted.value
  const price = formatMoney(reference_price, { currency: currencyOf(currency) })
  if (reference_at) return `${price}, ${relativeDay(reference_at) || formatDay(reference_at)} às ${formatTime(reference_at)}`
  return reference_date ? `Fechou a ${price} em ${formatDay(reference_date)}` : price
})
const priceHelp = computed(() => {
  const { priceType, side } = form.value
  if (priceType === 'limit') return `${side === 'buy' ? 'A compra' : 'A venda'} só acontece se o preço chegar a esse valor ou ${side === 'buy' ? 'menos' : 'mais'}.`
  if (crypto.value) return 'Usa o preço das 21h, quando começa o próximo dia de cripto.'
  return simulated.value ? 'Usa o preço da próxima abertura, que ainda ninguém sabe.' : 'Vale o preço da hora em que você enviar na corretora.'
})

function step(by: number) {
  form.value.quantity = toInputNumber(Math.max(1, (parseBrNumber(form.value.quantity) ?? 0) + by))
  emit('sized')
}
const sizeField = useTemplateRef<HTMLElement>('sizeField')
async function switchSize() {
  const toAmount = form.value.sizeBy === 'quantity'
  // Voltar para quantidade mantém o que o valor comprava.
  if (!toAmount && props.preview) form.value.quantity = toInputNumber(props.preview.quantity)
  form.value.sizeBy = toAmount ? 'amount' : 'quantity'
  emit('sized')
  await nextTick()
  sizeField.value?.querySelector('input')?.focus()
}
// "Definir um limite" abre com o último preço, mesmo que ele chegue depois do toque.
const reference = computed(() => quoted.value?.reference_price ?? props.lastClose)
const limitTouched = ref(false)
watch(() => form.value.asset?.symbol, () => {
  limitTouched.value = false
})
watch([() => form.value.priceType, reference], ([type, price]) => {
  if (type === 'limit' && price && !form.value.limit && !limitTouched.value) form.value.limit = toInputNumber(price, 2)
})
</script>

<template>
  <fieldset
    class="grid min-w-0 grid-cols-[minmax(0,1fr)] gap-6"
    :disabled="props.disabled"
  >
    <legend class="sr-only">
      Dados da ordem
    </legend>

    <p
      v-if="crypto"
      class="text-toned"
    >
      Em cripto, por enquanto, só simulação com dinheiro fictício.
    </p>
    <div v-else>
      <p class="mb-1.5 text-[0.9375rem] font-semibold">
        O que você quer fazer
      </p>
      <SegmentedControl
        v-model="form.executor"
        :options="EXECUTORS"
        label="O que você quer fazer"
        block
      />
      <p class="ic-meta mt-1.5">
        {{ simulated ? 'Treino com dinheiro fictício. Nada é enviado à corretora.' : 'Montamos os dados e você digita no app da sua corretora.' }}
      </p>
    </div>

    <UFormField
      label="Ativo"
      :help="props.assetNote || lastPrice || undefined"
    >
      <AssetPicker
        any-market
        :model-value="form.asset"
        :disabled="props.disabled || props.loadingAsset"
        :placeholder="props.loadingAsset ? 'Carregando…' : undefined"
        @update:model-value="emit('pick', $event)"
      />
    </UFormField>

    <div>
      <p class="mb-1.5 text-[0.9375rem] font-semibold">
        Operação
      </p>
      <SegmentedControl
        v-model="form.side"
        :options="SIDES"
        label="Operação"
        block
      />
    </div>

    <div
      ref="sizeField"
      class="relative"
    >
      <UButton
        variant="ghost"
        class="absolute -top-2.5 right-0 -mr-2.5"
        :disabled="props.disabled"
        :label="form.sizeBy === 'amount' ? 'Informar quantidade' : crypto ? 'Informar em dólar' : 'Informar em reais'"
        @click="switchSize"
      />
      <UFormField
        v-if="form.sizeBy === 'quantity'"
        :label="unit.many"
        :error="props.errors.quantity"
      >
        <UInput
          v-model="form.quantity"
          inputmode="decimal"
          autocomplete="off"
          class="w-full"
          :ui="{ base: crypto ? '' : 'px-12 text-center text-lg font-semibold md:text-lg', leading: 'ps-0.5', trailing: 'pe-0.5' }"
          @input="emit('sized')"
          @keydown.up.prevent="step(1)"
          @keydown.down.prevent="step(-1)"
        >
          <template
            v-if="!crypto"
            #leading
          >
            <UButton
              color="neutral"
              variant="ghost"
              icon="i-ph-minus-bold"
              tabindex="-1"
              :disabled="props.disabled"
              aria-label="Menos 1"
              @click="step(-1)"
            />
          </template>
          <template #trailing>
            <span
              v-if="crypto"
              class="pr-3 text-toned"
              translate="no"
            >{{ form.asset && assetLabel(form.asset).code }}</span>
            <UButton
              v-else
              color="neutral"
              variant="ghost"
              icon="i-ph-plus-bold"
              tabindex="-1"
              :disabled="props.disabled"
              aria-label="Mais 1"
              @click="step(1)"
            />
          </template>
        </UInput>
        <template
          v-if="form.side === 'sell' && props.preview?.available_quantity"
          #help
        >
          Você tem <PersonalNumber
            :value="props.preview.available_quantity"
            :decimals="decimalsOf(props.preview.available_quantity)"
          />{{ simulated ? ' na simulação' : '' }}.
        </template>
      </UFormField>
      <UFormField
        v-else
        label="Quanto usar"
        :error="props.errors.amount"
        help="Calculamos quantas unidades cabem neste valor, já com os custos."
      >
        <UInput
          v-model="form.amount"
          inputmode="decimal"
          autocomplete="off"
          class="w-full"
          :ui="{ leading: 'pointer-events-none text-toned', base: 'ps-13' }"
          @input="emit('sized')"
        >
          <template #leading>
            {{ symbol }}
          </template>
        </UInput>
      </UFormField>
    </div>

    <div>
      <p class="mb-1.5 text-[0.9375rem] font-semibold">
        Preço
      </p>
      <SegmentedControl
        v-model="form.priceType"
        :options="PRICES"
        label="Preço"
        block
      />
      <p class="ic-meta mt-1.5">
        {{ priceHelp }}
      </p>
    </div>

    <div
      v-if="form.priceType === 'limit'"
      class="grid grid-cols-[repeat(auto-fit,minmax(9rem,1fr))] items-start gap-3"
    >
      <UFormField
        :label="`Limite por ${unit.each}`"
        :error="props.errors.limit"
      >
        <UInput
          v-model="form.limit"
          inputmode="decimal"
          autocomplete="off"
          class="w-full"
          :ui="{ leading: 'pointer-events-none text-toned', base: 'ps-13' }"
          @input="limitTouched = true"
        >
          <template #leading>
            {{ symbol }}
          </template>
        </UInput>
      </UFormField>
      <UFormField
        label="Vale até"
        :error="props.errors.validUntil"
      >
        <UInput
          v-model="form.validUntil"
          type="date"
          :min="validity.min"
          :max="validity.max"
          class="w-full"
        />
      </UFormField>
    </div>
  </fieldset>
</template>
