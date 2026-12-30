import { refDebounced } from '@vueuse/core'
import type { Asset, Market } from '~/types/api'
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
      const found = await api.get('/api/v1/assets', { params: { query: { q, limit, market } }, signal: controller.signal })
      if (controller.signal.aborted) return
      results.value = found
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
