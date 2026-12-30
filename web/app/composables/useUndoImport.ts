import { messageOf } from '~/utils/api-errors'

/** Desfaz o último envio inteiro: bolsa, renda fixa e fundos saem juntos. */
export function useUndoImport() {
  const api = useApi()
  const lastImport = useLastImport()
  const portfolioChanged = usePortfolioChanged()
  const undoing = ref(false)
  const undone = ref(false)
  const problem = ref<string | null>(null)

  async function undo() {
    const done = lastImport.value
    if (!done?.batchId) return
    undoing.value = true
    problem.value = null
    try {
      await api.delete('/api/v1/portfolios/{portfolio_id}/imports/{batch_id}', {
        params: { path: { portfolio_id: done.portfolioId, batch_id: done.batchId } },
      })
      lastImport.value = null
      undone.value = true
      await portfolioChanged()
    } catch (error) {
      problem.value = messageOf(error)
    } finally {
      undoing.value = false
    }
  }
  return { undo, undoing, undone, problem }
}
