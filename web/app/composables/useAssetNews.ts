import type { Market } from '~/types/api'
import type { NewsItem } from '~/types/news'
import { MOVE_ITEMS } from '~/utils/news'

const FIRST = 3
/** Cabe a primeira tela, um "Mostrar mais" e o que "Por que mexeu?" já mostra. */
const PAGE = 20

/** Variação forte do último pregão, com até 3 textos do período. `missing` quando não houve. */
export function useAssetMove(market: Market, symbol: string) {
  const api = useApi()
  return useApiData(`asset-move:${market}:${symbol}`, async () => {
    const [move] = await api.get('/api/v1/assets/{market}/{symbol}/moves', { params: { path: { market, symbol }, query: { limit: 1 } } })
    return move?.is_latest_session ? { ...move, items: move.items.slice(0, MOVE_ITEMS) } : null
  })
}

/** Notícias e documentos do ativo, sem os de `alreadyShown`: 3 de início e mais 10 a cada pedido. */
export function useAssetNews(market: Market, symbol: string, alreadyShown: () => readonly NewsItem[]) {
  const api = useApi()
  return usePagedNews(
    `asset-news:${market}:${symbol}`,
    before => api.get('/api/v1/assets/{market}/{symbol}/news', { params: { path: { market, symbol }, query: { limit: PAGE, before } } }),
    { first: FIRST, alreadyShown },
  )
}
