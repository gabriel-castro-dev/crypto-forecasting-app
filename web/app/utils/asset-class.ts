import type { components } from '../types/openapi'
import type { AssetClass } from '../types/api'

/** Tudo que a pessoa pode ter: o que é negociado em bolsa, cripto, renda fixa e fundos. */
export type WealthClass = AssetClass | components['schemas']['OffExchangeClass']

interface ClassLook {
  /** Como aparece ao lado do nome: "FII". */
  label: string
  /** Como aparece em bloco e filtro: "FIIs". */
  plural: string
  /** Fundo e a cor do texto em cima, nos dois temas (tokens.css). */
  fill: string
}

/**
 * Mapa único de cor e nome por classe. Cor de classe só entra na tela por aqui, com `fill`, para o
 * texto em cima nunca ficar sem contraste. Quem mostra a cor mostra também o nome ou o código.
 */
export const CLASS_LOOK: Record<WealthClass, ClassLook> = {
  fixed_income: { label: 'Renda fixa', plural: 'Renda fixa', fill: 'bg-class-fixed-income text-on-class-fixed-income' },
  stock: { label: 'Ação', plural: 'Ações', fill: 'bg-class-stock text-on-class-stock' },
  fii: { label: 'FII', plural: 'FIIs', fill: 'bg-class-fii text-on-class-fii' },
  fund: { label: 'Fundo', plural: 'Fundos', fill: 'bg-class-fund text-on-class-fund' },
  etf: { label: 'ETF', plural: 'ETFs', fill: 'bg-class-etf text-on-class-etf' },
  bdr: { label: 'BDR', plural: 'BDRs', fill: 'bg-class-bdr text-on-class-bdr' },
  crypto: { label: 'Cripto', plural: 'Cripto', fill: 'bg-class-none text-on-class-none' },
}

export const WEALTH_CLASSES = Object.keys(CLASS_LOOK) as WealthClass[]

/** Sem classe conhecida, o quadradinho é neutro. */
export function classFill(assetClass: WealthClass | null | undefined): string {
  return assetClass ? CLASS_LOOK[assetClass].fill : 'bg-class-none text-on-class-none'
}
