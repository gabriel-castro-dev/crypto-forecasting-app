import type { NewsItem, NewsPage } from '~/types/news'
import { otherNews } from '~/utils/news'

interface PagedOptions {
  /** Quantas aparecem antes do primeiro "Mostrar mais". */
  first?: number
  /** Manchetes que ficam fora desta lista. */
  leaveOut?: (item: NewsItem) => boolean
  alreadyShown?: () => readonly NewsItem[]
}

const STEP = 10

/** Manchetes em páginas, mais 10 a cada pedido. `load` devolve `null` quando a lista não existe. */
export function usePagedNews(key: string, load: (before?: string) => Promise<NewsPage | null>, options: PagedOptions = {}) {
  const { first: firstCount = STEP, leaveOut = () => false, alreadyShown = () => [] } = options

  const first = useApiData(key, () => load())
  const older = shallowRef<NewsItem[]>([])
  /** `undefined` enquanto só a primeira página foi lida. */
  const olderCursor = shallowRef<string | null>()
  const wanted = ref(firstCount)
  const loadingMore = ref(false)
  const moreFailed = ref(false)

  const next = computed(() => (olderCursor.value === undefined ? first.data.value?.next_before : olderCursor.value) ?? null)
  const all = computed(() => otherNews([...(first.data.value?.items ?? []), ...older.value], alreadyShown()).filter(item => !leaveOut(item)))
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
        older.value = [...older.value, ...page?.items ?? []]
        olderCursor.value = page?.next_before ?? null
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

export type PagedNews = ReturnType<typeof usePagedNews>
