import { useElementSize } from '@vueuse/core'
import { rootScale } from '~/utils/scale'

/**
 * Leitura de gráfico em SVG: ponteiro, dedo e teclado movem o mesmo ponto (Design.md, seção 12).
 * `width` e o ponto vêm em px do desenho; quem desenha usa `rem()` ou `viewBox`.
 * ← → andam um passo, Home e End vão às pontas, Esc fecha o balão.
 */
export function useChartPointer(box: Readonly<Ref<HTMLElement | null>>, count: () => number, indexAt: (x: number) => number) {
  const { width: screenWidth } = useElementSize(box)
  const width = computed(() => screenWidth.value / rootScale())
  const active = ref<number | null>(null)

  watch(count, () => {
    active.value = null
  })

  const listeners = {
    pointermove: (event: PointerEvent) => {
      const left = box.value?.getBoundingClientRect().left ?? 0
      active.value = count() ? indexAt((event.clientX - left) / rootScale()) : null
    },
    pointerleave: () => {
      active.value = null
    },
    blur: () => {
      active.value = null
    },
    keydown: (event: KeyboardEvent) => {
      const last = count() - 1
      if (last < 0) return
      const current = active.value
      const target = {
        ArrowLeft: Math.max(0, (current ?? last + 1) - 1),
        ArrowRight: Math.min(last, (current ?? last) + 1),
        Home: 0,
        End: last,
        Escape: null,
      }[event.key]
      if (target === undefined) return
      event.preventDefault()
      active.value = target
    },
  }
  return { width, active, listeners }
}
