import { formatNumber } from './format'

/**
 * Lê número digitado do jeito brasileiro: `1.584,00`, `158,4`, `1.000`. Só com ponto, três casas
 * são milhar (`1.000`) e o resto é decimal (`158.40`, comum em teclado de celular).
 */
export function parseBrNumber(text: string): number | null {
  const clean = text.replace(/[\s\u00a0]|R\$/g, '')
  if (!/^\d[\d.,]*$|^,\d+$/.test(clean)) return null
  let normal = clean
  if (clean.includes(',')) {
    if (!/^(\d+|\d{1,3}(\.\d{3})+)?,\d*$/.test(clean)) return null
    normal = clean.replaceAll('.', '').replace(',', '.')
  } else if (/^\d{1,3}(\.\d{3})+$/.test(clean) && !clean.startsWith('0.')) {
    normal = clean.replaceAll('.', '')
  }
  const value = Number(normal)
  return Number.isFinite(value) ? value : null
}

/** Casas que o número realmente tem, até 8: quantidade inteira não ganha vírgula. */
export function decimalsOf(value: number, min = 0): number {
  const [, fraction = ''] = value.toFixed(8).replace(/0+$/, '').split('.')
  return Math.max(min, fraction.length)
}

/** Quantidade: `200`, `1.500`, `12,5`. */
export function formatUnits(value: number): string {
  return formatNumber(value, decimalsOf(value))
}

/** Para preencher um campo com um valor que já existe. */
export function toInputNumber(value: number, minDecimals = 0): string {
  return formatNumber(value, decimalsOf(value, minDecimals)).replaceAll('.', '')
}
