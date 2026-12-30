import type { PreferencesOut } from '~/types/api'

export type ThemePreference = PreferencesOut['theme'] & string

/**
 * Tema do app. O aparelho guarda a escolha para aplicar antes da primeira pintura; a preferência
 * salva na conta vale quando chega, a menos que a pessoa tenha acabado de mudar.
 */
export function useTheme() {
  const colorMode = useColorMode()
  const { update } = usePreferences()

  const preference = computed(() => colorMode.preference as ThemePreference)
  const isDark = computed(() => colorMode.value === 'dark')

  function setTheme(theme: ThemePreference) {
    colorMode.preference = theme
    return update({ theme })
  }

  return {
    preference,
    isDark,
    setTheme,
    toggleTheme: () => setTheme(isDark.value ? 'light' : 'dark'),
  }
}

/** Uma vez, no layout: aplica o tema salvo na conta. */
export function useThemeFromAccount() {
  const colorMode = useColorMode()
  const pending = usePendingPreferences()
  const { saved } = usePreferences()

  watch(() => saved.value?.theme, (theme) => {
    if (theme && !pending.value.theme) colorMode.preference = theme
  }, { immediate: true })
}
