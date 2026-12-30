import { messageOf } from '~/utils/api-errors'

/** Baixar os dados e apagar a conta (`/account`). O arquivo é montado e salvo só no aparelho. */
export function useAccountActions() {
  const api = useApi()
  const exporting = ref(false)
  const exportError = ref<string | null>(null)

  async function exportData() {
    exporting.value = true
    exportError.value = null
    try {
      const data = await api.get('/api/v1/account/export')
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }))
      const link = document.createElement('a')
      link.href = url
      link.download = 'investclaro-meus-dados.json'
      link.click()
      // O navegador ainda lê o endereço depois do clique.
      setTimeout(() => URL.revokeObjectURL(url), 10_000)
    } catch (error) {
      exportError.value = messageOf(error)
    } finally {
      exporting.value = false
    }
  }

  return { exporting, exportError, exportData, deleteAccount: () => api.delete('/api/v1/account') }
}
