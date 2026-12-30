import type { Fund } from '~/types/portfolio'

/** `00.000.000/0001-01`. Desde 2026 o CNPJ pode ter letras. */
export function formatCnpj(cnpj: string): string {
  const clean = cnpj.replace(/[^0-9A-Za-z]/g, '')
  return clean.length === 14 ? clean.replace(/^(.{2})(.{3})(.{3})(.{4})(.{2})$/, '$1.$2.$3/$4-$5') : cnpj
}

const SMALL_WORDS = new Set(['de', 'da', 'do', 'das', 'dos', 'e', 'em'])
const ACRONYMS = new Set(['FIA', 'FIM', 'FIF', 'FIC', 'FI', 'FIRF', 'FICFIM', 'FICFIA', 'RF', 'CP', 'LP', 'IE', 'DI', 'CDI', 'BDR', 'FII', 'RL', 'II', 'III', 'IV'])

/** Nome todo em maiúsculas vira nome comum: "LITORAL CREDITO FIA" → "Litoral Credito FIA". */
export function fundTitle(name: string): string {
  if (name !== name.toUpperCase()) return name
  return name.split(' ').map((word, i) => {
    if (ACRONYMS.has(word)) return word
    const lower = word.toLowerCase()
    return i && SMALL_WORDS.has(lower) ? lower : lower.charAt(0).toUpperCase() + lower.slice(1)
  }).join(' ')
}

/** Fundo que o app não ligou à CVM e tem opções para a pessoa escolher. */
export function needsAnswer(fund: Pick<Fund, 'cnpj' | 'candidates'>): boolean {
  return !fund.cnpj && !!fund.candidates?.length
}
