import { refDebounced } from '@vueuse/core'
import type { Asset, Market } from '~/types/api'
import { searchTerms } from '~/utils/asset-name'
import { unwrapApiError } from '~/utils/api-errors'

/** Busca nos dois mercados (`/assets?q=`), ou só em `market`, com espera curta e cancelamento da anterior. */
export function useAssetSearch(term: Ref<string>, limit = 8, market?: Market) {
  const api = useApi()
  // A API recusa estes caracteres.
  const query = computed(() => term.value.replace(/["\\%*]/g, '').trim().slice(0, 40))
  const settled = refDebounced(query, 250)

  const results = shallowRef<Asset[]>([])
  const status = ref<'idle' | 'pending' | 'success' | 'error'>('idle')

  watch(query, (q) => {
    status.value = q ? 'pending' : 'idle'
    if (!q) results.value = []
  }, { immediate: true })

  watch(settled, async (q, _before, onCleanup) => {
    if (!q) return
    const controller = new AbortController()
    onCleanup(() => controller.abort())
    try {
      const answers = await Promise.all(searchTerms(q).map(term =>
        api.get('/api/v1/assets', { params: { query: { q: term, limit, market } }, signal: controller.signal })))
      if (controller.signal.aborted) return
      const found = new Map(answers.flat().map(asset => [`${asset.market}:${asset.symbol}`, asset]))
      results.value = [...found.values()].slice(0, limit)
      status.value = 'success'
    } catch (error) {
      if (controller.signal.aborted) return
      results.value = []
      status.value = 'error'
      if (!unwrapApiError(error)) throw error
    }
  }, { immediate: true })

  return { results, status, query }
}
