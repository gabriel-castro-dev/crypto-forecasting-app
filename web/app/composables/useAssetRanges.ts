import type { MaybeRefOrGetter } from 'vue'
import type { Market } from '~/types/api'
import { rangesFromAssetForecast, rangesFromCryptoForecasts, type PriceRange } from '~/utils/price-range'

/** Faixas de um ativo, uma por prazo. Cripto ainda vem da rota antiga, de 1 a 7 dias. */
export function useAssetRanges(market: MaybeRefOrGetter<Market>, symbol: MaybeRefOrGetter<string>) {
  const api = useApi()
  return useApiData<PriceRange[]>(
    () => `asset-ranges:${toValue(market)}:${toValue(symbol)}`,
    async () => {
      const [m, s] = [toValue(market), toValue(symbol)]
      const ranges = m === 'crypto'
        ? rangesFromCryptoForecasts(await api.get('/api/v1/forecasts', { params: { query: { symbol: s } } }))
        : rangesFromAssetForecast(await api.get('/api/v1/assets/{market}/{symbol}/forecast', { params: { path: { market: m, symbol: s } } }))
      return ranges.length ? ranges : null
    },
  )
}
