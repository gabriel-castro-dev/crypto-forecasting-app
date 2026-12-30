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

/** `#RRGGBB` com transparência. */
export function withAlpha(hex: string, alpha: number): string {
  const [r, g, b] = [1, 3, 5].map(i => Number.parseInt(hex.slice(i, i + 2), 16))
  return `rgba(${r}, ${g}, ${b}, ${alpha})`
}

/** Cores derivadas das telas de gráfico avançado. Verde e vermelho só nas velas e no volume delas. */
export function advancedPalette(colors: ChartColors) {
  return {
    candle: {
      up: colors.up,
      // Vazada: corpo na cor do painel, com contorno na cor da alta.
      upBody: colors.surface,
      down: colors.down,
      upSoft: withAlpha(colors.up, 0.3),
      downSoft: withAlpha(colors.down, 0.3),
      upHist: withAlpha(colors.up, 0.5),
      downHist: withAlpha(colors.down, 0.5),
    },
    macdSignal: colors.c2,
    bollingerFill: withAlpha(colors.c1, 0.08),
    rsiBand: withAlpha(colors.c1, 0.08),
    scenario: { best: colors.c3, expected: colors.c1, worst: colors.c4 },
    monteCarlo: {
      best: colors.c3,
      base: colors.c1,
      worst: colors.c4,
      path: withAlpha(colors.axis, 0.12),
      band: colors.band,
      observed: colors.line,
      cut: colors.axis,
    },
  }
}
