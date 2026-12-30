import type { Ticker24h } from '~/types/api'

/** Último snapshot 24h dos ativos de cripto acompanhados. Só o Início provisório ainda usa. */
export function useTickers24h() {
  const api = useApi()
  return useAsyncData<Ticker24h[]>('tickers24h', () => api.get('/api/v1/tickers/24h', { params: { query: { tracked: true } } }), {
    default: () => [],
  })
}
