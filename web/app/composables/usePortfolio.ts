import type { MaybeRefOrGetter } from 'vue'
import type { components } from '~/types/openapi'
import type { Period, Summary } from '~/types/portfolio'
import { dropCopies } from '~/utils/local-copy'
import { isEmptyWealth } from '~/utils/home'
import { isEmptyPortfolio } from '~/utils/portfolio'

type PortfolioItem = components['schemas']['PortfolioOut']

/** Todas as leituras de carteira usam chaves com este começo. */
const KEY = 'portfolio:'

/** Carteira aberta neste aparelho, quando a pessoa tem mais de uma. */
export const PORTFOLIO_CHOICE_KEY = 'ic:portfolio'

let listing: { sub: string | null, list: Promise<PortfolioItem[]> } | null = null
/** `/summary` a caminho: o sino e a tela pedem juntos, e a API responde uma vez. */
let reading: { sub: string | null, id: string, summary: Promise<Summary> } | null = null

/** As carteiras reais e a que está aberta. Várias telas perguntam ao mesmo tempo; a API responde uma vez. */
export function useRealPortfolio() {
  const api = useApi()
  const { id: accountId } = useAccount()

  function all(): Promise<PortfolioItem[]> {
    const sub = accountId.value
    if (listing?.sub === sub) return listing.list
    const list = api.get('/api/v1/portfolios').then(found => found.filter(portfolio => portfolio.kind === 'real'))
    const search = { sub, list }
    listing = search
    // Falha ou "não tem" não ficam guardados: a próxima tela pergunta de novo.
    const forget = () => {
      if (listing === search) listing = null
    }
    list.then(found => found.length || forget(), forget)
    return list
  }

  /** `null` quando a pessoa ainda não tem carteira. */
  async function current(): Promise<PortfolioItem | null> {
    const list = await all()
    const chosen = localStorage.getItem(PORTFOLIO_CHOICE_KEY)
    return list.find(portfolio => portfolio.id === chosen) ?? list[0] ?? null
  }

  const find = async () => (await current())?.id ?? null

  async function create(name: string): Promise<string> {
    const created = await api.post('/api/v1/portfolios', { body: { name, kind: 'real' } })
    listing = null
    return created.id
  }

  async function rename(id: string, name: string) {
    await api.patch('/api/v1/portfolios/{portfolio_id}', { params: { path: { portfolio_id: id } }, body: { name } })
    listing = null
    await refreshNuxtData(`${KEY}list`)
  }

  /** Cria a carteira na primeira importação ou no primeiro lançamento. */
  const ensure = async () => await find() ?? await create('Minha carteira')

  function readSummary(id: string): Promise<Summary> {
    const sub = accountId.value
    if (reading?.sub === sub && reading.id === id) return reading.summary
    const summary = api.get('/api/v1/portfolios/{portfolio_id}/summary', { params: { path: { portfolio_id: id } } })
    const request = { sub, id, summary }
    reading = request
    const forget = () => {
      if (reading === request) reading = null
    }
    summary.then(forget, forget)
    return summary
  }

  /** Abre outra carteira. A página recarrega para nenhum valor da anterior ficar na tela. */
  function open(id: string, path = '/carteira') {
    localStorage.setItem(PORTFOLIO_CHOICE_KEY, id)
    if (accountId.value) dropCopies(localStorage, accountId.value, KEY)
    window.location.assign(path)
  }

  return { all, current, find, ensure, create, rename, open, readSummary }
}

/** Nome da carteira aberta e as outras, para o topo do Início e da Carteira. */
export function usePortfolioList() {
  const { all, current } = useRealPortfolio()
  return useApiData(`${KEY}list`, async () => ({ list: await all(), current: await current() }), { copy: () => null, background: true })
}

/** Tudo que a pessoa tem: total, meses, ano, o que vai cair e a faixa. `wealth: null` é quem ainda não tem carteira. */
export function usePortfolioWealth() {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData(`${KEY}wealth`, async () => {
    const id = await find()
    if (!id) return { wealth: null }
    const wealth = await api.get('/api/v1/portfolios/{portfolio_id}/wealth', { params: { path: { portfolio_id: id } } })
    return { wealth: isEmptyWealth(wealth) ? null : wealth }
  }, { copy: ({ wealth }) => wealth?.value_date ?? null })
}

/** Bolsa: valor, posições e pendências. `data` com `summary: null` é quem ainda não tem carteira. */
export function usePortfolioSummary(options: { background?: boolean } = {}) {
  const { find, readSummary } = useRealPortfolio()
  return useApiData(`${KEY}summary`, async () => {
    const id = await find()
    if (!id) return { id, summary: null }
    const summary = await readSummary(id)
    return { id, summary: isEmptyPortfolio(summary) ? null : summary }
  }, { copy: ({ summary }) => summary?.session_date ?? null, ...options })
}

/** Renda fixa, papel a papel. `null` para quem ainda não tem carteira. */
export function usePortfolioFixedIncome() {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData(`${KEY}fixed-income`, async () => {
    const id = await find()
    return id ? api.get('/api/v1/portfolios/{portfolio_id}/fixed-income', { params: { path: { portfolio_id: id } } }) : null
  }, { copy: () => null })
}

/** Aplicações e resgates de renda fixa, do mais novo para o mais antigo. */
export function usePortfolioPaperMovements() {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData(`${KEY}paper-movements`, async () => {
    const id = await find()
    return id ? api.get('/api/v1/portfolios/{portfolio_id}/fixed-income/movements', { params: { path: { portfolio_id: id } } }) : null
  })
}

/** Fundos de investimento, com os lançamentos de cada um. */
export function usePortfolioFunds() {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData(`${KEY}funds`, async () => {
    const id = await find()
    return id ? api.get('/api/v1/portfolios/{portfolio_id}/funds', { params: { path: { portfolio_id: id } } }) : null
  }, { copy: () => null })
}

/** O que está para cair na conta: a ficha usa o valor no vencimento. */
export function usePortfolioComing() {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData(`${KEY}coming`, async () => {
    const id = await find()
    if (!id) return null
    const wealth = await api.get('/api/v1/portfolios/{portfolio_id}/wealth', { params: { path: { portfolio_id: id }, query: { months: 1 } } })
    return wealth.upcoming
  })
}

export function usePortfolioIncome() {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData(`${KEY}income`, async () => {
    const id = await find()
    return id ? api.get('/api/v1/portfolios/{portfolio_id}/income', { params: { path: { portfolio_id: id } } }) : null
  }, { copy: () => null })
}

export function usePortfolioRisk() {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData(`${KEY}risk`, async () => {
    const id = await find()
    return id ? api.get('/api/v1/portfolios/{portfolio_id}/risk', { params: { path: { portfolio_id: id } } }) : null
  }, { copy: () => null })
}

export function usePortfolioPerformance(period: Ref<Period>) {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData(() => `${KEY}performance:${period.value}`, async () => {
    const wanted = period.value
    const id = await find()
    return id ? api.get('/api/v1/portfolios/{portfolio_id}/performance', { params: { path: { portfolio_id: id }, query: { period: wanted } } }) : null
  }, { keepPrevious: true, copy: data => data.points.at(-1)?.date ?? null })
}

/**
 * Vendas de um ano, mês a mês. Sem `year`, o ano atual ou, com prazo aberto de um mês do ano
 * passado (dezembro vence em janeiro), o ano dele.
 */
export function usePortfolioSales(year: Ref<number | null>) {
  const api = useApi()
  const { find } = useRealPortfolio()
  const { resolvedMonth } = useSalesResolved()
  return useApiData(() => `${KEY}sales:${year.value ?? ''}`, async () => {
    const wanted = year.value
    const id = await find()
    if (!id) return null
    const read = (year?: number) => api.get('/api/v1/portfolios/{portfolio_id}/sales-tax', { params: { path: { portfolio_id: id }, query: { year } } })
    const sales = await read(wanted ?? undefined)
    const due = sales.reminder?.month
    if (wanted !== null || !due || due === resolvedMonth.value) return sales
    const dueYear = Number(due.slice(0, 4))
    return dueYear === sales.year ? sales : read(dueYear)
  }, { keepPrevious: true })
}

/** O que a pessoa tem de um ativo da B3. `missing` quando não tem carteira ou não tem o ativo. */
export function usePortfolioPosition(symbol: MaybeRefOrGetter<string>) {
  const api = useApi()
  const { find } = useRealPortfolio()
  return useApiData(() => `${KEY}position:${toValue(symbol)}`, async () => {
    const wanted = toValue(symbol)
    const id = await find()
    if (!id) return null
    const { positions } = await api.get('/api/v1/portfolios/{portfolio_id}/summary', { params: { path: { portfolio_id: id } } })
    return positions.find(position => position.market === 'b3' && position.symbol === wanted) ?? null
  })
}

/**
 * Chame depois de gravar: descarta as cópias com os valores antigos e atualiza o que estiver
 * na tela. As outras telas buscam de novo ao abrir.
 */
export function usePortfolioChanged() {
  const nuxtApp = useNuxtApp()
  const { id: accountId } = useAccount()
  return async () => {
    // Uma leitura pedida antes de gravar traria os valores antigos.
    reading = null
    if (accountId.value) dropCopies(localStorage, accountId.value, KEY)
    await refreshNuxtData(Object.keys(nuxtApp.payload.data).filter(key => key.startsWith(KEY)))
  }
}

/** Resultado da última importação, mostrado uma vez na Carteira, com "Desfazer". */
export const useLastImport = () => useState<{ portfolioId: string, batchId: string | null, imported: number } | null>('ic-last-import', () => null)
