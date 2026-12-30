import type { components } from '~/types/openapi'

/** Campos da B3 que chegam com a fase 1; até lá, a tela só não avisa sobre atraso. */
type B3Freshness = components['schemas']['SourceFreshnessOut'] & { sessions_behind?: number | null }

/** Quantos fechamentos da B3 faltam. Zero quando está em dia ou quando não dá para saber. */
export function useMarketDelay() {
  const api = useApi()
  const { data } = useApiData('freshness', () => api.get('/api/v1/freshness'))
  return computed(() => {
    const b3 = data.value?.find(source => source.source === 'b3_daily_bars') as B3Freshness | undefined
    return b3?.status === 'stale' ? b3.sessions_behind ?? 0 : 0
  })
}
