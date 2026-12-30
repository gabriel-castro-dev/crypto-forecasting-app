import { MONTHS_SHORT } from './portfolio'

/** Medidas dos gráficos de barra. Puro: o componente só desenha o que sai daqui. */
const LABEL_ABOVE = 22
const LABEL_BELOW = 24
const MIN_BAR = 3

export interface MonthBar {
  /** `2026-12` ou `2026-12-31`. */
  month: string
  /** Quanto rendeu, em reais. `null` antes de a carteira existir. */
  value: number | null
  /** Valor da carteira no fim do mês, em reais. */
  total?: number | null
  /** Quanto rendeu em porcentagem: é o que aparece com os valores ocultos. */
  pct?: number | null
}

/** Barras em volta do zero, em pixels a partir do topo. Sobra espaço para o número de cada uma. */
export function monthBars(months: readonly MonthBar[], height: number) {
  const values = months.map(month => month.value ?? 0)
  const high = Math.max(0, ...values)
  const low = Math.min(0, ...values)
  const usable = height - LABEL_ABOVE - (low < 0 ? LABEL_BELOW : 0)
  const scale = high > low ? usable / (high - low) : 0
  // Sem nada para mostrar, a linha do zero fica embaixo.
  const zero = LABEL_ABOVE + (scale ? high * scale : usable)
  return {
    zero,
    bars: months.map(({ month, value }) => {
      const label = MONTHS_SHORT[Number(month.slice(5, 7)) - 1] ?? ''
      if (value === null) return { label, value, top: zero, height: 0, labelTop: zero, falls: false }
      const falls = value < 0
      const size = Math.max(Math.abs(value) * scale, MIN_BAR)
      return {
        label,
        value,
        falls,
        height: size,
        top: falls ? zero + 2 : zero - size,
        labelTop: falls ? zero + size + 4 : zero - size - 21,
      }
    }),
  }
}

/** Largura de cada barra, de 0 a 50% do espaço: metade é queda, metade é alta. */
export function halfWidths(values: readonly number[]): number[] {
  const biggest = Math.max(...values.map(Math.abs), 0)
  return values.map(value => (biggest ? Math.abs(value) / biggest * 50 : 0))
}
