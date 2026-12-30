import type { Asset, AssetClass, Market } from '~/types/api'

/** Tipo do ativo como aparece ao lado do nome. */
export const ASSET_CLASS_LABEL: Record<AssetClass, string> = {
  stock: 'Ação',
  etf: 'ETF',
  fii: 'FII',
  bdr: 'BDR',
  crypto: 'Cripto',
}

export const MARKET_OPTIONS: { value: Market, label: string }[] = [
  { value: 'b3', label: 'Ações' },
  { value: 'crypto', label: 'Cripto' },
]

export function assetPath(market: Market, symbol: string): string {
  return `/ativo/${market}/${encodeURIComponent(symbol)}`
}

/** O que um campo de escolha de ativo precisa saber. */
export type PickedAsset = Pick<Asset, 'symbol' | 'name' | 'asset_class'> & Partial<Pick<Asset, 'market'>>
