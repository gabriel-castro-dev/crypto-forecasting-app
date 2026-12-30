/** Ibovespa e dólar do último pregão, para a linha do Início. */
export function useMarketIndexes() {
  const api = useApi()
  return useApiData('market-indexes', () => api.get('/api/v1/market/indexes'))
}
