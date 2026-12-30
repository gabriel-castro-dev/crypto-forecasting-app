import type { OrderDetail } from '~/types/orders'
import { messageOf } from '~/utils/api-errors'

/** Cancelar e "Não executei". Repetir é seguro: o servidor devolve a ordem como já está. */
export function useOrderActions(onDone: (order: OrderDetail) => unknown) {
  const api = useApi()
  const { source: notices } = useNotifications()
  const busy = ref<string | null>(null)
  const problem = ref<string | null>(null)

  async function run(name: string, id: string, path: '/api/v1/orders/{order_id}/cancel' | '/api/v1/orders/{order_id}/not_executed') {
    if (busy.value) return
    busy.value = name
    problem.value = null
    try {
      await onDone(await api.post(path, { params: { path: { order_id: id } } }))
      // A pergunta sai do sino e do Início.
      void notices.refresh()
    } catch (error) {
      problem.value = messageOf(error)
    } finally {
      busy.value = null
    }
  }

  return {
    busy,
    problem,
    cancel: (id: string) => run('cancel', id, '/api/v1/orders/{order_id}/cancel'),
    notExecuted: (id: string) => run(`not-executed:${id}`, id, '/api/v1/orders/{order_id}/not_executed'),
  }
}
