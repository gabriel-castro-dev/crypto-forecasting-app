import type { Timeframe } from '~/types/api'
import { assetPath } from '~/utils/assets'
import { DEFAULT_TIMEFRAME, isTimeframe } from '~/utils/constants'

/**
 * Estado dos gráficos de cripto na URL (`/ativo/crypto/BTCUSDT?tf=1h`): link que dá para
 * compartilhar e que volta igual depois do login. `tf` inválido vira o padrão.
 */
export function useDashboardQuery() {
  const route = useRoute()
  const router = useRouter()

  const symbol = computed<string | null>({
    get: () => {
      const raw = (route.params as Record<string, unknown>).symbol
      return typeof raw === 'string' && raw ? raw.toUpperCase() : null
    },
    set: value => void router.push(value ? { path: assetPath('crypto', value), query: route.query } : '/descobrir'),
  })

  const tf = computed<Timeframe>({
    get: () => (isTimeframe(route.query.tf) ? route.query.tf : DEFAULT_TIMEFRAME),
    set: value => void router.replace({ query: { ...route.query, tf: value } }),
  })

  return { symbol, tf }
}
