import { usePreferredReducedMotion } from '@vueuse/core'
import type { MaybeComputedElementRef } from '@vueuse/core'

/**
 * Redução de movimento: gráficos e trajetórias aparecem completos.
 * Reativo — a preferência pode mudar com a aba aberta.
 */
export function useReducedMotion(): ComputedRef<boolean> {
  const pref = usePreferredReducedMotion()
  return computed(() => pref.value === 'reduce')
}

/**
 * "Entrou no viewport" — uma única vez, para desenhos progressivos (trajetória
 * SVG, arcos de horizonte, Monte Carlo). Sob redução de movimento nasce `true`:
 * o desenho aparece completo, sem animação progressiva.
 */
export function useEnterOnce(
  target: MaybeComputedElementRef,
  threshold = 0.2,
): Ref<boolean> {
  const entered = ref(false)
  const reduced = useReducedMotion()

  onMounted(() => {
    if (reduced.value) entered.value = true
  })

  const { stop } = useIntersectionObserver(target, (entries) => {
    if (!entries[0]?.isIntersecting) return
    entered.value = true
    stop()
  }, { threshold })

  return entered
}
