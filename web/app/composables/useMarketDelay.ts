/** Quantos fechamentos da B3 faltam. Zero quando está em dia ou quando não dá para saber. */
export function useMarketDelay() {
  const api = useApi()
  const { data } = useApiData('freshness', () => api.get('/api/v1/freshness'))
  return computed(() => {
    const b3 = data.value?.find(source => source.source === 'b3_daily_bars')
    return b3?.status === 'stale' ? b3.sessions_behind ?? 0 : 0
  })
}
