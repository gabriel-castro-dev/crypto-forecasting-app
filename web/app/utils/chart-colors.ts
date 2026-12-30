/** Nomes das variáveis do tema usadas em gráfico (Design.md, seção 5). */
const VARIABLES = {
  line: '--ic-line',
  line2: '--ic-line-2',
  line3: '--ic-line-3',
  line4: '--ic-line-4',
  bandFrom: '--ic-range-from',
  band: '--ic-range-to',
  bandEdge: '--ic-range-edge',
  sun: '--ic-sun',
  halo: '--ic-halo',
  grid: '--ic-grid',
  text: '--ic-text',
  axis: '--ic-text-2',
  surface: '--ic-surface',
  border: '--ic-border',
  up: '--ic-up',
  down: '--ic-down',
} as const

export type ChartColorName = keyof typeof VARIABLES
export type ChartColors = Record<ChartColorName, string>

/** Canvas e Lightweight Charts não leem variável CSS: aqui saem os valores do tema atual. */
export function readChartColors(element: Element = document.documentElement): ChartColors {
  const style = getComputedStyle(element)
  return Object.fromEntries(
    Object.entries(VARIABLES).map(([name, variable]) => [name, style.getPropertyValue(variable).trim()]),
  ) as ChartColors
}

/** Para legenda e amostra em HTML/SVG, que trocam sozinhas com o tema. */
export function chartColorVar(name: ChartColorName): string {
  return `var(${VARIABLES[name]})`
}
