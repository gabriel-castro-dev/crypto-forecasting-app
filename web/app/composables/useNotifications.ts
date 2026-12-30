import type { InjectionKey } from 'vue'
import { ruleChanges } from '#build/mudancas'
import type { Holdings } from '~/utils/rule-changes'
import { noticeGroups, withRuleChange, type Notifications } from '~/utils/notifications'

/** A API aceita até 50 chaves por vez. */
const KEYS_PER_CALL = 50

/** Avisos do sino, com a mudança de regra que pode afetar a carteira. */
function createNotifications() {
  const api = useApi()
  const { find, readSummary } = useRealPortfolio()
  /** Lidos agora, antes de a API confirmar. */
  const readHere = ref<ReadonlySet<string>>(new Set())

  const source = useApiData<Notifications>('portfolio:notifications', () => api.get('/api/v1/notifications'), { copy: () => null, background: true })

  /** Só para saber se a regra pode afetar a pessoa. O sino não espera por isto e segue sem ela. */
  const positions = useApiData<Holdings['positions']>('portfolio:notifications-positions', async () => {
    const id = ruleChanges.length ? await find() : null
    return id ? (await readSummary(id)).positions.map(({ symbol, asset_class }) => ({ symbol, asset_class })) : []
  })

  const items = computed(() => {
    if (!source.data.value) return []
    return withRuleChange(source.data.value, ruleChanges, positions.data.value ?? []).items
      .map(item => (readHere.value.has(item.key) ? { ...item, is_read: true } : item))
  })
  const unread = computed(() => items.value.filter(item => !item.is_read))

  async function markRead(keys: readonly string[]) {
    const fresh = unread.value.map(item => item.key).filter(key => keys.includes(key))
    if (!fresh.length) return
    const before = readHere.value
    readHere.value = new Set([...before, ...fresh])
    try {
      for (let i = 0; i < fresh.length; i += KEYS_PER_CALL) {
        await api.post('/api/v1/notifications/read', { body: { keys: fresh.slice(i, i + KEYS_PER_CALL) } })
      }
    } catch {
      // Volta a aparecer como não lido; a pessoa pode tocar de novo.
      readHere.value = new Set([...readHere.value].filter(key => !fresh.includes(key)))
    }
  }

  return {
    source,
    groups: computed(() => noticeGroups(items.value, source.data.value?.see_now)),
    unreadCount: computed(() => unread.value.length),
    markRead,
    markAllRead: () => markRead(unread.value.map(item => item.key)),
  }
}

const NOTIFICATIONS: InjectionKey<ReturnType<typeof createNotifications>> = Symbol('avisos')

/** Uma vez, no layout: a busca é uma só para todas as telas. */
export function provideNotifications() {
  const notifications = createNotifications()
  provide(NOTIFICATIONS, notifications)
  return notifications
}

export function useNotifications() {
  const notifications = inject(NOTIFICATIONS)
  if (!notifications) throw new Error('useNotifications: falta provideNotifications() no layout')
  return notifications
}
