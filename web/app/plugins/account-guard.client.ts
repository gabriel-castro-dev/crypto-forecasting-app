import { clearCopies } from '~/utils/local-copy'
import { CHANGES_OPENED_KEY } from '~/utils/rule-changes'
import { SALES_RESOLVED_KEY } from '~/utils/sales'
import { SPLITS_SETTLED_KEY } from '~/utils/splits'

/**
 * Dados de uma pessoa não sobrevivem à sessão dela: ao sair, quando a sessão vence, ao apagar a
 * conta e quando entra outra pessoa, apaga as cópias do aparelho e o que está em memória.
 * Depende do plugin do Supabase, que restaura a sessão antes deste rodar.
 */
export default defineNuxtPlugin({
  name: 'ic-account-guard',
  setup() {
    const { id } = useAccount()
    const router = useRouter()
    const pendingPreferences = usePendingPreferences()

    watch(id, (current, previous) => {
      clearCopies(localStorage, current)
      // Com outra pessoa, ou ninguém, o que ela marcou no aparelho também sai. Ao abrir o site, `previous` é vazio.
      if (!current || previous) {
        for (const key of [PORTFOLIO_CHOICE_KEY, SALES_RESOLVED_KEY, CHANGES_OPENED_KEY, SPLITS_SETTLED_KEY]) localStorage.removeItem(key)
      }
      if (!previous) return
      pendingPreferences.value = {}
      clearNuxtData()
      // Saiu por outra aba: esta não pode ficar aberta e vazia.
      if (!current && document.hidden) void router.push('/login')
    }, { immediate: true, flush: 'sync' })
  },
})
