<script setup lang="ts">
import type { PickedAsset } from '~/utils/assets'
import { assetLabel } from '~/utils/asset-label'
import { toInputNumber } from '~/utils/br-number'
import { assetBackTarget } from '~/utils/nav'
import { assetFromQuery, formFromQuery, readOrderForm, startingSize } from '~/utils/order-form'

/**
 * Nova ordem: um formulário para simular e preparar, com o resumo como confirmação.
 * `?market=&symbol=&side=&modo=simular|preparar` escolhe o começo.
 */
useHead({ title: 'Nova ordem' })
const route = useRoute()
const api = useApi()
const back = assetBackTarget(window.history.state?.back, '/ordens')

const form = ref(formFromQuery(route.query))
const reading = computed(() => readOrderForm(form.value))
const body = computed(() => reading.value.body)
const executor = computed(() => (form.value.asset?.market === 'crypto' ? 'simulated' : form.value.executor))
const { preview, error, updating, refresh } = useOrderPreview(body)
const fresh = computed(() => (updating.value ? null : preview.value))

// Pergunta ao abrir: a pessoa não pode preencher tudo para só então saber que não dá.
const orders = useApiData('orders', () => api.get('/api/v1/orders'))
const unavailable = computed(() => orders.phase.value === 'unavailable' || error.value?.kind === 'unavailable')

// ---------- Ativo ----------

const loadingAsset = ref(false)
const assetNote = ref('')
const lastClose = ref<number | null>(null)
/** A quantidade é sugestão nossa até a pessoa mexer nela. */
const suggested = ref(true)

function suggestSize() {
  if (form.value.asset && suggested.value) Object.assign(form.value, startingSize(form.value.asset.asset_class, form.value.side))
}
function pick(asset: PickedAsset | null) {
  form.value.asset = asset && { ...asset, market: asset.market ?? 'b3' }
  lastClose.value = null
  form.value.limit = ''
  form.value.priceType = 'market'
  assetNote.value = ''
  suggested.value = true
  suggestSize()
}

onMounted(async () => {
  const wanted = assetFromQuery(route.query)
  if (!wanted) return
  loadingAsset.value = true
  try {
    const asset = await api.get('/api/v1/assets/{market}/{symbol}', { params: { path: wanted } })
    pick(asset)
    lastClose.value = asset.last_bar?.close ?? null
  } catch {
    assetNote.value = `Não conseguimos abrir ${assetLabel(wanted).code}. Escolha o ativo na lista.`
  } finally {
    loadingAsset.value = false
  }
})

// ---------- Ocultar valores ----------

const { hidden } = useHiddenValues()
const concealed = ref(hidden.value)
watch(hidden, (now) => {
  concealed.value = now
})

// Venda abre com tudo o que a pessoa tem. Com valores ocultos, o campo entregaria a posição.
watch(() => [form.value.side, executor.value], suggestSize)
watch([fresh, concealed], () => {
  const available = fresh.value?.available_quantity
  if (form.value.side !== 'sell' || !suggested.value || concealed.value || !available || available <= 0) return
  form.value.quantity = toInputNumber(available)
})

// ---------- Confirmar ----------

const { sending, unsure, refusal, confirm, retry } = useOrderConfirm()
watch(body, () => {
  refusal.value = null
})

async function submit(send: typeof retry) {
  const order = await send()
  // Voltar, no navegador, não pode reabrir um resumo já confirmado.
  if (order) await navigateTo(`/ordens/${order.id}`, { replace: true })
  // Recusada: algo mudou desde o resumo (saldo, preço). Traz o resumo em dia.
  else if (refusal.value) await refresh()
}
function confirmShown() {
  const shown = fresh.value
  if (!shown || !body.value || concealed.value) return
  const { amount: _, ...order } = body.value
  void submit(() => confirm({ ...order, quantity: shown.quantity }))
}
</script>

<template>
  <div>
    <ScreenHeader
      title="Nova ordem"
      :back="back"
      :search="false"
      :bell="false"
    />
    <AppNotice
      v-if="unavailable"
      class="mb-7 max-w-[720px]"
      kind="next"
      icon="i-ph-hourglass-bold"
      title="Ordens ainda não estão disponíveis"
      description="Por enquanto, não dá para simular nem preparar. Estamos preparando esta parte."
    />
    <div class="grid grid-cols-[minmax(0,1fr)] items-start gap-9 wide:grid-cols-[minmax(0,1fr)_400px] wide:gap-16">
      <OrderFields
        v-model="form"
        :errors="reading.errors"
        :preview="fresh"
        :last-close="lastClose"
        :loading-asset="loadingAsset"
        :asset-note="assetNote"
        :disabled="sending || unsure || unavailable"
        @pick="pick"
        @sized="suggested = false"
      />
      <OrderSummary
        v-if="!unavailable"
        v-model:concealed="concealed"
        class="wide:sticky wide:top-7"
        :executor="executor"
        :preview="preview"
        :updating="updating"
        :error="error"
        :missing="loadingAsset ? null : reading.missing ?? (Object.keys(reading.errors).length ? 'Corrija o campo marcado para ver o resumo.' : null)"
        :sending="sending"
        :unsure="unsure"
        :refusal="refusal"
        @confirm="confirmShown"
        @retry="submit(retry)"
        @reload="refresh"
      />
    </div>
  </div>
</template>
