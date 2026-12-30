import type { OrderIn } from '~/types/orders'

/** Confirma a ordem uma vez só, mesmo quando a resposta se perde. */
export function useOrderConfirm() {
  const api = useApi()
  return useSafeSend((body: Omit<OrderIn, 'idempotency_key'> & { idempotency_key: string }) => api.post('/api/v1/orders', { body }))
}
