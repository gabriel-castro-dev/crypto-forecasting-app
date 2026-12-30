import { useLocalStorage } from '@vueuse/core'
import type { Market } from '~/types/api'
import { parseRemembered, resolveMarket, type RememberedMarket } from '~/utils/discover'

/** Mercado aberto em Descobrir, lembrado neste aparelho. `null` enquanto as preferências carregam. */
export function useDiscoverMarket(fromUrl: () => Market | null) {
  const { preferences, status } = usePreferences()
  const remembered = useLocalStorage<RememberedMarket | null>('ic-discover-market', null, {
    serializer: { read: parseRemembered, write: value => JSON.stringify(value) },
  })
  // Preferências fora do ar não travam a tela: abre em Ações.
  const preferred = computed<Market | null>(() => preferences.value?.default_market ?? (status.value === 'error' ? 'b3' : null))
  const market = computed(() => resolveMarket({ fromUrl: fromUrl(), remembered: remembered.value, preferred: preferred.value }))

  function remember(choice: Market) {
    remembered.value = { market: choice, preferred: preferred.value ?? 'b3' }
  }
  return { market, remember }
}
