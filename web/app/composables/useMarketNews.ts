import type { NewsTopic } from '~/types/news'
import type { WealthClass } from '~/utils/asset-class'
import { isOpinion, labelEffects } from '~/utils/news-feed'

/** Leituras da tela Notícias. As que dependem da carteira começam por `portfolio:` e se renovam com ela. */

const PAGE = 30
/** Anúncios que contam como novos na tela. */
/** A B3 costuma publicar dias depois da decisão: em 7 dias, a lista ficaria quase sempre vazia. */
const PAYOUT_DAYS = 15

/** Resumo do último pregão. Sem carteira, ou sem conseguir achá-la, vem só o mercado. */
export function useMarketSession() {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData('portfolio:market-session', async () => {
    const id = await find().catch(() => null)
    return api.get('/api/v1/market/session', { params: { query: { portfolio_id: id ?? undefined } } })
  })
}

/** Manchetes e documentos que citam o que a pessoa tem. `missing` quando ela não tem carteira. */
export function usePortfolioHeadlines() {
  const api = useApi()
  const { find } = useRealPortfolio()
  return usePagedNews('portfolio:headlines', async (before) => {
    const id = await find()
    return id ? api.get('/api/v1/portfolios/{portfolio_id}/news', { params: { path: { portfolio_id: id }, query: { limit: PAGE, before } } }) : null
  }, { leaveOut: isOpinion })
}

/** Manchetes da B3 de alguns assuntos. */
export function useTopicNews(topics: readonly NewsTopic[]) {
  const api = useApi()
  return usePagedNews(`news:${topics.join('+')}`, before =>
    api.get('/api/v1/news', { params: { query: { market: 'b3', topic: [...topics], limit: PAGE, before } } }))
}

export const ECONOMY_TOPICS = ['economy', 'world', 'market_close'] as const satisfies readonly NewsTopic[]

/**
 * O que a pessoa tem, para dar cor e contexto às manchetes. É apoio: sem estes dados, a lista
 * aparece igual, neutra.
 */
export function useNewsContext() {
  const api = useApi()
  const { find } = useRealPortfolio()
  const portfolio = usePortfolioSummary()
  const labels = useApiData('portfolio:news-labels', async () => {
    const id = await find()
    return id ? api.get('/api/v1/portfolios/{portfolio_id}/news-labels', { params: { path: { portfolio_id: id } } }) : null
  })

  const positions = computed(() => portfolio.data.value?.summary?.positions ?? [])
  const classes = computed(() => new Map<string, WealthClass>(positions.value.flatMap(({ symbol, asset_class }) => (asset_class ? [[symbol, asset_class]] : []))))
  return {
    positions,
    classes,
    effects: computed(() => labelEffects(labels.data.value?.effects ?? [], classes.value)),
    /** Falta saber o que mexe com a carteira. */
    loading: computed(() => labels.phase.value === 'loading' || portfolio.phase.value === 'loading'),
  }
}

export type NewsContext = ReturnType<typeof useNewsContext>

/** Dividendos anunciados nos últimos 15 dias. `mine` é `null` para quem não tem carteira. */
export function useMarketPayouts() {
  const api = useApi()
  const { find } = useRealPortfolio()
  const wanted = ref(20)
  const source = useApiData(() => `portfolio:market-payouts:${wanted.value}`, async () => {
    const limit = wanted.value
    const id = await find()
    const read = (owner: 'all' | 'mine' | 'others', limit: number) =>
      api.get('/api/v1/market/payouts', { params: { query: { portfolio_id: id ?? undefined, owner, days: PAYOUT_DAYS, limit } } })
    if (!id) return { mine: null, others: await read('all', limit) }
    const [mine, others] = await Promise.all([read('mine', 100), read('others', limit)])
    return { mine: mine.items, others }
  }, { keepPrevious: true })
  /** A API aceita até 100 por vez. */
  const hasMore = computed(() => {
    const others = source.data.value?.others
    return !!others && others.items.length < Math.min(others.total, 100)
  })
  return {
    source,
    hasMore,
    showMore: () => {
      wanted.value = Math.min(wanted.value + 20, 100)
    },
  }
}
