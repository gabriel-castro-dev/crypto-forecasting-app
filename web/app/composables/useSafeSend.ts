import { messageOf, unwrapApiError } from '~/utils/api-errors'

/**
 * Grava uma vez só. A chave nasce no primeiro envio e se repete enquanto o conteúdo for o mesmo.
 * Quando não dá para saber se foi salvo (rede ou 5xx), `unsure` trava o formulário: a única saída
 * é reenviar o mesmo pedido, que o servidor reconhece pela chave.
 */
export function useSafeSend<Body extends object, Result>(post: (body: Body & { idempotency_key: string }) => Promise<Result>) {
  const sending = ref(false)
  const unsure = ref(false)
  const refusal = ref<string | null>(null)
  let attempt: { content: string, body: Body & { idempotency_key: string } } | null = null

  async function send(): Promise<Result | null> {
    if (sending.value || !attempt) return null
    sending.value = true
    refusal.value = null
    try {
      const saved = await post(attempt.body)
      unsure.value = false
      return saved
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
    confirm(body: Body) {
      const content = JSON.stringify(body)
      if (attempt?.content !== content) attempt = { content, body: { ...body, idempotency_key: crypto.randomUUID() } }
      return send()
    },
    /** Reenvia exatamente o mesmo pedido, com a mesma chave. */
    retry: send,
    /** O próximo envio é outro, mesmo com dados iguais: duas compras iguais no mesmo dia existem. */
    startOver() {
      attempt = null
    },
  }
}
