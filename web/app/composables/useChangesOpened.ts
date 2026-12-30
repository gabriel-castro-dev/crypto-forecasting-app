import { useLocalStorage } from '@vueuse/core'
import { CHANGES_OPENED_KEY, noticeVersion, type RuleChange } from '~/utils/rule-changes'

/** Avisos de mudança que a pessoa já abriu: só neste aparelho e só para ela. */
export function useChangesOpened() {
  const { id: accountId } = useAccount()
  const saved = useLocalStorage(CHANGES_OPENED_KEY, { sub: '', opened: [] as string[] })
  const opened = computed(() => (accountId.value && saved.value.sub === accountId.value ? saved.value.opened : []))
  return {
    opened,
    markOpened: (change: RuleChange) => {
      const version = noticeVersion(change)
      if (!opened.value.includes(version)) saved.value = { sub: accountId.value ?? '', opened: [...opened.value, version] }
    },
  }
}
