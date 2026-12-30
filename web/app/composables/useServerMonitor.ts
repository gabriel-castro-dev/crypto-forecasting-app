import { useNow } from '@vueuse/core'
import { createServerMonitor, WAKING_AFTER_MS, type ServerMonitor } from '~/utils/server-monitor'

const useWaitingSince = () => useState<number | null>('ic-waiting-since', () => null)

/** Monitor único do app, alimentado pelo `useApi`. */
export function useServerMonitor(): ServerMonitor {
  const nuxtApp = useNuxtApp() as unknown as { _icServerMonitor?: ServerMonitor }
  const waitingSince = useWaitingSince()
  return nuxtApp._icServerMonitor ??= createServerMonitor((since) => {
    waitingSince.value = since
  })
}

/** Quantos blocos estão mostrando a cópia do aparelho. Com cópia, o aviso de espera não aparece. */
export const useCopiesOnScreen = () => useState<number>('ic-copies-on-screen', () => 0)

/** API acordando: sem resposta há 5 s e sem cópia na tela (Design.md, seção 9). */
export function useServerWaking() {
  const waitingSince = useWaitingSince()
  const copies = useCopiesOnScreen()
  const now = useNow({ interval: 1_000 })
  const elapsed = computed(() => (waitingSince.value === null ? 0 : Math.max(0, now.value.getTime() - waitingSince.value)))

  return {
    waking: computed(() => elapsed.value >= WAKING_AFTER_MS && copies.value === 0),
    seconds: computed(() => Math.floor(elapsed.value / 1_000)),
  }
}
