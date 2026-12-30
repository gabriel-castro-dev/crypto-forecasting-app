import type { LocationQuery } from 'vue-router'
import type { AssetClass, AssetList, Market, VolatilityLevel } from '~/types/api'
import { formatNumber } from './format'

export const PAGE_SIZE = 20

export const LIST_OPTIONS: { value: AssetList, label: string }[] = [
  { value: 'most_traded', label: 'Mais negociados' },
  { value: 'gainers', label: 'Maiores altas' },
  { value: 'losers', label: 'Maiores baixas' },
]

export type ClassFilter = 'todos' | Exclude<AssetClass, 'crypto'>

export const CLASS_OPTIONS: { value: ClassFilter, label: string }[] = [
  { value: 'todos', label: 'Todos' },
  { value: 'stock', label: 'Ações' },
  { value: 'fii', label: 'FIIs' },
  { value: 'etf', label: 'ETFs' },
  { value: 'bdr', label: 'BDRs' },
]

export const VOLATILITY_LABEL: Record<VolatilityLevel, string> = {
  low: 'Baixa',
  medium: 'Média',
  high: 'Alta',
  very_high: 'Muito alta',
}

export const VOLATILITY_HELP = 'Quanto o preço costuma variar. Baixa: menos de 25% ao ano. Média: até 40%. Alta: até 60%.'

/** `1,42 bi`, `864 mi`, `18,6 mi`: três algarismos bastam para comparar volume. */
export function compactVolume(value: number): string {
  const scaled = value >= 1e9 ? value / 1e9 : value >= 1e6 ? value / 1e6 : null
  if (scaled === null) return formatNumber(value, 0)
  return `${formatNumber(scaled, scaled >= 100 ? 0 : scaled >= 10 ? 1 : 2)} ${value >= 1e9 ? 'bi' : 'mi'}`
}

/** Endereço em português → valores da API. */
const LIST_QUERY: Record<string, AssetList> = { negociados: 'most_traded', altas: 'gainers', baixas: 'losers' }
const CLASS_QUERY: Record<string, ClassFilter> = { acoes: 'stock', fiis: 'fii', etfs: 'etf', bdrs: 'bdr' }
const keyOf = (map: Record<string, string>, value: string) => Object.keys(map).find(key => map[key] === value)

export interface DiscoverState { market: Market | null, assetClass: ClassFilter, list: AssetList, q: string }

export function readDiscoverQuery(query: LocationQuery): DiscoverState {
  const text = (value: LocationQuery[string] | undefined) => (typeof value === 'string' ? value : '')
  const market = text(query.mercado)
  return {
    market: market === 'b3' || market === 'crypto' ? market : null,
    assetClass: CLASS_QUERY[text(query.tipo)] ?? 'todos',
    list: LIST_QUERY[text(query.lista)] ?? 'most_traded',
    q: text(query.q).slice(0, 40),
  }
}

/** Só o que difere do padrão vai para o endereço; o tipo não existe em cripto. */
export function writeDiscoverQuery(state: DiscoverState): Record<string, string> {
  const query: Record<string, string> = {}
  if (state.market) query.mercado = state.market
  const assetClass = keyOf(CLASS_QUERY, state.assetClass)
  if (assetClass && state.market !== 'crypto') query.tipo = assetClass
  if (state.list !== 'most_traded') query.lista = keyOf(LIST_QUERY, state.list)!
  if (state.q) query.q = state.q
  return query
}

/** Última escolha no aparelho e o mercado padrão que valia quando ela foi feita. */
export interface RememberedMarket { market: Market, preferred: Market }

/**
 * Qual mercado abre: o do endereço, o último escolhido ou o padrão do Perfil. Trocar o padrão no
 * Perfil depois da última escolha faz o Perfil valer de novo. `null` enquanto não dá para saber.
 */
export function resolveMarket(input: {
  fromUrl: Market | null
  remembered: RememberedMarket | null
  /** `null` enquanto as preferências carregam. */
  preferred: Market | null
}): Market | null {
  const { fromUrl, remembered, preferred } = input
  if (fromUrl) return fromUrl
  if (remembered && (preferred === null || remembered.preferred === preferred)) return remembered.market
  return preferred
}

export function parseRemembered(raw: string): RememberedMarket | null {
  try {
    const value = JSON.parse(raw) as Partial<RememberedMarket> | null
    const valid = (market: unknown) => market === 'b3' || market === 'crypto'
    return value && valid(value.market) && valid(value.preferred) ? value as RememberedMarket : null
  } catch {
    return null
  }
}
