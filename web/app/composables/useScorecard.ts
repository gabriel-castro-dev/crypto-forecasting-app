/** Placar da B3. Cripto ainda usa outra previsão e não entra nele. */
export function useScorecard() {
  const api = useApi()
  return useApiData('scorecard:b3', () => api.get('/api/v1/forecasts/scorecard', { params: { query: { market: 'b3' } } }))
}
