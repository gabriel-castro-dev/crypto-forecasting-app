import type { Market } from '~/types/api'
import type { NewsItem } from '~/types/news'
import { MOVE_ITEMS, otherNews } from '~/utils/news'

const FIRST = 3
const STEP = 10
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
  const load = (before?: string) => api.get('/api/v1/assets/{market}/{symbol}/news', { params: { path: { market, symbol }, query: { limit: PAGE, before } } })

  const first = useApiData(`asset-news:${market}:${symbol}`, () => load())
  const older = shallowRef<NewsItem[]>([])
  /** `undefined` enquanto só a primeira página foi lida. */
  const olderCursor = shallowRef<string | null>()
  const wanted = ref(FIRST)
  const loadingMore = ref(false)
  const moreFailed = ref(false)

  const next = computed(() => (olderCursor.value === undefined ? first.data.value?.next_before : olderCursor.value) ?? null)
  const all = computed(() => otherNews([...(first.data.value?.items ?? []), ...older.value], alreadyShown()))
  const items = computed(() => all.value.slice(0, wanted.value))
  const hasMore = computed(() => all.value.length > items.value.length || next.value !== null)

  async function showMore() {
    if (loadingMore.value) return
    const target = items.value.length + STEP
    loadingMore.value = true
    moreFailed.value = false
    try {
      while (all.value.length < target && next.value) {
        const page = await load(next.value)
        older.value = [...older.value, ...page.items]
        olderCursor.value = page.next_before ?? null
      }
    } catch {
      moreFailed.value = true
    } finally {
      // Numa falha, ainda mostra o que já tinha chegado.
      wanted.value = target
      loadingMore.value = false
    }
  }

  return { first, items, hasMore, showMore, loadingMore, moreFailed }
}
