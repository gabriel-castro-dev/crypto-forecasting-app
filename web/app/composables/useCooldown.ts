import { useIntervalFn } from '@vueuse/core'

/** Contagem regressiva em segundos, para não reenviar o mesmo e-mail em seguida. */
export function useCooldown(seconds = 60) {
  const remaining = ref(0)
  const { pause, resume } = useIntervalFn(() => {
    remaining.value -= 1
    if (remaining.value <= 0) pause()
  }, 1_000, { immediate: false })

  function start() {
    remaining.value = seconds
    resume()
  }
  return { remaining, start }
}
