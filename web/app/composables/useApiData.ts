import type { MaybeRefOrGetter } from 'vue'
import { unwrapApiError } from '~/utils/api-errors'
import { resolveDataView } from '~/utils/data-view'
import { readCopy, writeCopy, type LocalCopy } from '~/utils/local-copy'

interface ApiDataOptions<T> {
  /** Ao mudar a chave (período, filtro), mantém o dado anterior esmaecido até o novo chegar. */
  keepPrevious?: boolean
  /**
   * Guarda a última resposta no aparelho e abre a tela com ela. Recebe a resposta e devolve a
   * data dos preços. Só para Início e Carteira; nada de CPF, conta, token ou arquivo importado.
   */
  copy?: (data: T) => string | null
  /** Dado de apoio (nome no topo, sino): a cópia dele não esconde o "Ligando o servidor" da tela. */
  background?: boolean
}

/**
 * Leitura da API com todos os estados do Design.md, seção 9. Use com `<DataState>`.
 *
 * const lista = useApiData(() => `lista:${tipo.value}`, () => api.get('/api/v1/assets/lists', …))
 *
 * `load` lança em caso de erro (é o que o `useApi` faz); devolver `null` significa "não existe".
 */
export function useApiData<T>(key: MaybeRefOrGetter<string>, load: () => Promise<T | null>, options: ApiDataOptions<T> = {}) {
  const { id: accountId } = useAccount()
  const activeKey = computed(() => toValue(key))

  const copy = shallowRef<LocalCopy<T> | null>(null)
  // `held` sobrevive a uma atualização que falhou: o useAsyncData zera o dado no erro.
  const held = shallowRef<{ key: string, data: T } | null>(null)

  watch(activeKey, (current) => {
    const sub = accountId.value
    copy.value = options.copy && sub ? readCopy<T>(localStorage, sub, current) : null
  }, { immediate: true })

  const request = useAsyncData<T | null>(activeKey, async () => {
    const requestedKey = activeKey.value
    const sub = accountId.value
    const data = await load()
    // Se a pessoa saiu enquanto a resposta vinha, nada é gravado.
    if (options.copy && data !== null && sub && sub === accountId.value) {
      writeCopy(localStorage, sub, requestedKey, { data, dataDate: options.copy(data), seenAt: new Date().toISOString() })
    }
    return data
  }, { default: () => null })

  watch(request.data, (data) => {
    if (data !== null) held.value = { key: activeKey.value, data: data as T }
  }, { immediate: true, flush: 'sync' })

  const error = computed(() => (request.status.value === 'error' ? unwrapApiError(request.error.value) : null))

  const view = computed(() => {
    const ofThisKey = held.value?.key === activeKey.value ? held.value.data : null
    return resolveDataView<T>({
      status: request.status.value,
      error: error.value,
      current: (request.data.value as T | null) ?? ofThisKey,
      copy: copy.value?.data ?? null,
      previous: options.keepPrevious ? held.value?.data ?? null : null,
    })
  })

  const isCopy = computed(() => view.value.source === 'copy')
  if (!options.background) {
    const copies = useCopiesOnScreen()
    watch(isCopy, (now, before) => {
      if (now !== Boolean(before)) copies.value += now ? 1 : -1
    }, { immediate: true })
    onScopeDispose(() => {
      if (isCopy.value) copies.value -= 1
    })
  }

  return {
    data: computed(() => view.value.data),
    phase: computed(() => view.value.phase),
    /** Trocando período ou filtro: esmaecer o que está na tela. */
    dimmed: computed(() => view.value.source === 'previous'),
    updating: computed(() => view.value.updating),
    updateFailed: computed(() => view.value.updateFailed),
    /** Datas da cópia, enquanto ela estiver na tela. */
    copy: computed(() => (isCopy.value && copy.value ? { dataDate: copy.value.dataDate, seenAt: copy.value.seenAt } : null)),
    error,
    refresh: async () => {
      await request.refresh()
    },
  }
}

export type ApiData<T> = ReturnType<typeof useApiData<T>>
