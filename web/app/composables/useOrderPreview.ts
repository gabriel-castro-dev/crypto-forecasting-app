import { refDebounced } from '@vueuse/core'
import type { OrderPreview, OrderPreviewIn } from '~/types/orders'
import type { ApiError } from '~/utils/api-errors'
import { unwrapApiError } from '~/utils/api-errors'

/**
 * Resumo da ordem, refeito a cada mudança do formulário. O anterior fica na tela, marcado com
 * `updating`, até o novo chegar: quem confirma só pode confirmar o que está vendo.
 */
export function useOrderPreview(body: Ref<OrderPreviewIn | null>) {
  const api = useApi()
  const wanted = computed(() => (body.value ? JSON.stringify(body.value) : ''))
  const settled = refDebounced(wanted, 250)
  const answer = shallowRef<{ of: string, preview: OrderPreview | null, error: ApiError | null }>({ of: '', preview: null, error: null })
  let controller: AbortController | undefined

  async function load(of: string) {
    controller?.abort()
    if (!of) {
      answer.value = { of, preview: null, error: null }
      return
    }
    const mine = controller = new AbortController()
    try {
      const preview = await api.post('/api/v1/orders/preview', { body: JSON.parse(of) as OrderPreviewIn, signal: mine.signal })
      if (!mine.signal.aborted) answer.value = { of, preview, error: null }
    } catch (cause) {
      if (mine.signal.aborted) return
      const error = unwrapApiError(cause)
      if (!error) throw cause
      answer.value = { of, preview: null, error }
    }
  }
  watch(settled, load, { immediate: true })
  onScopeDispose(() => controller?.abort())

  return {
    preview: computed(() => (wanted.value ? answer.value.preview : null)),
    error: computed(() => (answer.value.of === wanted.value ? answer.value.error : null)),
    updating: computed(() => answer.value.of !== wanted.value),
    refresh: async () => {
      const of = wanted.value
      answer.value = { ...answer.value, of: '' }
      await load(of)
    },
  }
}
