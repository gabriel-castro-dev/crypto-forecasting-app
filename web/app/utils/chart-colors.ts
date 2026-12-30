/** Nomes das variáveis do tema usadas em gráfico (Design.md, seção 7). */
const VARIABLES = {
  c1: '--ic-c1',
  c2: '--ic-c2',
  c3: '--ic-c3',
  c4: '--ic-c4',
  line: '--ic-line',
  band: '--ic-band',
  bandEdge: '--ic-band-edge',
  grid: '--ic-grid',
  text: '--ic-text',
  axis: '--ic-text-3',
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
