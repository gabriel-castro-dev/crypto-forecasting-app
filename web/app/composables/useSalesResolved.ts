import { useLocalStorage } from '@vueuse/core'
import { SALES_RESOLVED_KEY } from '~/utils/sales'

/** "Já resolvi" no lembrete de vendas: vale para um mês, só neste aparelho e só para esta pessoa. */
export function useSalesResolved() {
  const { id: accountId } = useAccount()
  const saved = useLocalStorage(SALES_RESOLVED_KEY, { sub: '', month: '' })
  return {
    resolvedMonth: computed(() => (accountId.value && saved.value.sub === accountId.value ? saved.value.month : null)),
    resolve: (month: string) => {
      saved.value = { sub: accountId.value ?? '', month }
    },
  }
}
