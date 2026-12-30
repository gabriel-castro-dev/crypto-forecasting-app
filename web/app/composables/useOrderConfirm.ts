import type { OrderDetail, OrderIn } from '~/types/orders'
import { messageOf, unwrapApiError } from '~/utils/api-errors'

type OrderBody = Omit<OrderIn, 'idempotency_key'>

/**
 * Envia a ordem uma vez só. A chave nasce com o resumo confirmado e se repete enquanto o conteúdo
 * for o mesmo. Quando não dá para saber se a ordem foi salva (rede ou 5xx), `unsure` trava o
 * formulário: a única saída é reenviar o mesmo pedido, que nunca cria uma segunda ordem.
 */
export function useOrderConfirm() {
  const api = useApi()
  const sending = ref(false)
  const unsure = ref(false)
  const refusal = ref<string | null>(null)
  let attempt: { content: string, body: OrderIn } | null = null

  async function send(): Promise<OrderDetail | null> {
    if (sending.value || !attempt) return null
    sending.value = true
    refusal.value = null
    try {
      const order = await api.post('/api/v1/orders', { body: attempt.body })
      unsure.value = false
      return order
    } catch (cause) {
      const kind = unwrapApiError(cause)?.kind
      unsure.value = kind === 'network' || kind === 'server'
      if (!unsure.value) {
        attempt = null
        refusal.value = messageOf(cause)
      }
      return null
    } finally {
      sending.value = false
    }
  }

  return {
    sending,
    unsure,
    refusal,
    confirm(body: OrderBody) {
      const content = JSON.stringify(body)
      if (attempt?.content !== content) attempt = { content, body: { ...body, idempotency_key: crypto.randomUUID() } }
      return send()
    },
    /** Reenvia exatamente o mesmo pedido, com a mesma chave. */
    retry: send,
  }
}
