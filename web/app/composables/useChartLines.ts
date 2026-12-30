import { useLocalStorage } from '@vueuse/core'
import type { ChartColorName } from '~/utils/chart-colors'
import type { LineKey } from '~/utils/price-chart'

export interface ChartLine { key: LineKey, label: string, color: ChartColorName, dash: 'solid' | 'dashed' | 'dotted' }

/** Linhas do modo avançado. A cor é da média, não da ordem em que ela foi ligada. */
export const CHART_LINES: readonly ChartLine[] = [
  { key: 'sma_20', label: 'Média 20', color: 'line2', dash: 'solid' },
  { key: 'sma_50', label: 'Média 50', color: 'line3', dash: 'dashed' },
  { key: 'sma_200', label: 'Média 200', color: 'line4', dash: 'dotted' },
  { key: 'rsi_14', label: 'IFR 14', color: 'line', dash: 'solid' },
]

const DEFAULTS: Record<LineKey, boolean> = { sma_20: true, sma_50: true, sma_200: false, rsi_14: true }

/** Quais linhas aparecem. Fica no aparelho. */
export function useChartLines() {
  const shown = useLocalStorage<Record<LineKey, boolean>>('ic-chart-lines', DEFAULTS, { mergeDefaults: true })
  return {
    shown,
    lines: computed(() => CHART_LINES.filter(line => shown.value[line.key])),
    toggle: (key: LineKey, value: boolean) => {
      shown.value = { ...shown.value, [key]: value }
    },
  }
}
