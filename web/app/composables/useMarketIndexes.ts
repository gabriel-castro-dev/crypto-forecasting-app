/** Ibovespa e dólar do último pregão, para a linha do Início. Abre com a cópia, para a tela não descer depois. */
export function useMarketIndexes() {
  const api = useApi()
  return useApiData('market-indexes', () => api.get('/api/v1/market/indexes'), { copy: data => data.session_date, background: true })
}
