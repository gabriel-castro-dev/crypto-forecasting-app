import type { MaybeRefOrGetter } from 'vue'
import type { DailyBar, Market } from '~/types/api'
import { periodStart, type Period } from '~/utils/price-chart'

const PAGE = 1000

const dayBefore = (date: string) => new Date(Date.parse(date) - 86_400_000).toISOString().slice(0, 10)

/** Barras diárias do período, da mais nova para a mais antiga. Cinco anos passam do teto da API e vêm em partes. */
export function useAssetBars(market: MaybeRefOrGetter<Market>, symbol: MaybeRefOrGetter<string>, period: MaybeRefOrGetter<Period>) {
  const api = useApi()
  return useApiData<DailyBar[]>(
    () => `asset-bars:${toValue(market)}:${toValue(symbol)}:${toValue(period)}`,
    async () => {
      const path = { market: toValue(market), symbol: toValue(symbol) }
      const start = periodStart(toValue(period))
      const bars: DailyBar[] = []
      let end: string | undefined
      while (true) {
        const page = await api.get('/api/v1/assets/{market}/{symbol}/bars', { params: { path, query: { start, end, limit: PAGE } } })
        bars.push(...page)
        const oldest = page.at(-1)
        if (page.length < PAGE || !oldest) break
        end = dayBefore(oldest.trade_date)
      }
      return bars.length ? bars : null
    },
    { keepPrevious: true },
  )
}
