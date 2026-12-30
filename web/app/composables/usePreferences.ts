import type { PreferencesIn, PreferencesOut } from '~/types/api'

export type PreferencesPatch = Partial<Pick<PreferencesOut, 'display_name' | 'theme' | 'default_market' | 'advanced_mode' | 'chart'>>

/** Mudanças ainda sem confirmação da API. */
export const usePendingPreferences = () => useState<PreferencesPatch>('ic-preferences-pending', () => ({}))

let saving: Promise<boolean> | null = null

/**
 * Preferências da pessoa (GET/PUT /api/v1/preferences). Cada opção salva sozinha:
 * `update({ theme: 'dark' })` muda a tela na hora e grava em seguida.
 *
 * O PUT troca o documento inteiro, então ele sempre parte do que já está salvo. Isso preserva
 * telefone e avisos por e-mail, que ficaram fora da tela até a fase 9.
 */
export function usePreferences() {
  const api = useApi()
  const pending = usePendingPreferences()
  const saveFailed = useState<boolean>('ic-preferences-save-failed', () => false)
  const isSaving = useState<boolean>('ic-preferences-saving', () => false)

  const { data: saved, status, refresh } = useAsyncData<PreferencesOut | null>(
    'preferences',
    () => api.get('/api/v1/preferences'),
    { default: () => null },
  )

  const preferences = computed(() => (saved.value ? { ...saved.value, ...pending.value } : null))

  async function flush(): Promise<boolean> {
    while (Object.keys(pending.value).length) {
      const patch = pending.value
      const current = saved.value ?? await api.get('/api/v1/preferences')
      const { email: _, ...document } = { ...current, ...patch }
      const result = await api.put('/api/v1/preferences', { body: document as PreferencesIn })
      // Só sai da fila o que foi enviado; o que mudou no meio do caminho vai na próxima volta.
      pending.value = Object.fromEntries(
        Object.entries(pending.value).filter(([key, value]) => patch[key as keyof PreferencesPatch] !== value),
      )
      saved.value = result
    }
    return true
  }

  /** Devolve `false` quando não conseguiu gravar; a tela volta ao que está salvo. */
  function update(patch: PreferencesPatch): Promise<boolean> {
    pending.value = { ...pending.value, ...patch }
    saveFailed.value = false
    isSaving.value = true
    saving ??= flush().catch(() => {
      pending.value = {}
      saveFailed.value = true
      return false
    }).finally(() => {
      saving = null
      isSaving.value = false
    })
    return saving
  }

  return { preferences, saved, status, refresh, update, saving: isSaving, saveFailed }
}

/** Nome mostrado no menu. */
export function useAccountIdentity() {
  const account = useAccount()
  const { preferences } = usePreferences()

  const email = computed(() => preferences.value?.email ?? account.email.value ?? '')
  const name = computed(() => preferences.value?.display_name?.trim() || email.value.split('@')[0] || 'Perfil')

  return { email, name }
}
