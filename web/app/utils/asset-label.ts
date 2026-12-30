import type { AssetClass, Market } from '~/types/api'
import { assetName } from './asset-name'
import { baseAsset, symbolName } from './constants'

/** Como o ativo aparece na tela. A API devolve o par inteiro em cripto (`ETHUSDT`), sem nome. */
export function assetLabel(asset: { market: Market, symbol: string, name?: string | null }): { code: string, name: string } {
  if (asset.market === 'b3') return { code: asset.symbol, name: assetName(asset.symbol, asset.name) ?? '' }
  const known = symbolName(asset.symbol)?.split(' / ')[0]
  const given = asset.name && asset.name !== asset.symbol ? asset.name : undefined
  return { code: baseAsset(asset.symbol), name: known ?? given ?? '' }
}

/** Unidade do ativo: "por ação", "200 cotas". */
export function assetUnit(assetClass: AssetClass, quantity = 1): string {
  const one = Math.abs(quantity) === 1
  if (assetClass === 'stock') return one ? 'ação' : 'ações'
  if (assetClass === 'fii' || assetClass === 'etf') return one ? 'cota' : 'cotas'
  if (assetClass === 'bdr') return one ? 'BDR' : 'BDRs'
  return one ? 'unidade' : 'unidades'
}
