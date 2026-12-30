import type { Asset, Market } from '~/types/api'

export const MARKET_OPTIONS: { value: Market, label: string }[] = [
  { value: 'b3', label: 'Ações' },
  { value: 'crypto', label: 'Cripto' },
]

export function assetPath(market: Market, symbol: string): string {
  return `/ativo/${market}/${encodeURIComponent(symbol)}`
}

/** O que um campo de escolha de ativo precisa saber. */
export type PickedAsset = Pick<Asset, 'symbol' | 'name' | 'asset_class'> & Partial<Pick<Asset, 'market'>>
