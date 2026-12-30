/** Formatação de números em pt-BR. Tudo determinístico e testável em Node. */

export const EM_DASH = '—'

/** Casas decimais adequadas à magnitude de um preço (113.512,3 · 0,2310 · 0,00001234). */
export function priceDecimals(value: number): number {
  const abs = Math.abs(value)
  if (abs >= 1000) return 1
  if (abs >= 100) return 2
  if (abs >= 1) return 3
  if (abs >= 0.01) return 4
  if (abs >= 0.0001) return 6
  return 8
}

export function formatNumber(value: number | null | undefined, decimals = 2, opts: { sign?: boolean } = {}): string {
  if (value === null || value === undefined || Number.isNaN(value)) return EM_DASH
  const fixed = Math.abs(value).toFixed(decimals)
  const [intPart = '0', fracPart] = fixed.split('.')
  const grouped = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
  const body = fracPart ? `${grouped},${fracPart}` : grouped
  if (value < 0) return `−${body}`
  if (opts.sign && value > 0) return `+${body}`
  return body
}

/** Variação: `+1,84%` · `−0,62%` · `0,00%` (sem sinal quando não mudou). */
export function formatPercent(value: number | null | undefined, decimals = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return EM_DASH
  return `${formatNumber(value, decimals, { sign: true })}%`
}

export type Tone = 'up' | 'down' | 'flat'

export function toneOf(value: number | null | undefined): Tone | null {
  if (value === null || value === undefined || Number.isNaN(value)) return null
  if (value > 0) return 'up'
  if (value < 0) return 'down'
  return 'flat'
}

/** Seta de codificação secundária (nunca só cor): ▲ alta · ▼ baixa · '' sem variação. */
export function arrowOf(value: number | null | undefined): string {
  const tone = toneOf(value)
  if (tone === 'up') return '▲'
  if (tone === 'down') return '▼'
  return ''
}
