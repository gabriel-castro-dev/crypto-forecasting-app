import { useMutationObserver } from '@vueuse/core'
import { readChartColors, type ChartColors } from '~/utils/chart-colors'

/**
 * Cores de gráfico do tema atual. Mudam junto com a classe do <html>:
 * `watch(colors, c => chart.applyOptions(…))`, sem recriar o gráfico.
 */
export function useChartColors(): Readonly<Ref<ChartColors>> {
  const colors = shallowRef(readChartColors())
  useMutationObserver(document.documentElement, () => {
    colors.value = readChartColors()
  }, { attributes: true, attributeFilter: ['class'] })
  return colors
}
