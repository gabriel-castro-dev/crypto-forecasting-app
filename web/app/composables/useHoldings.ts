import type { ApiData } from '~/composables/useApiData'
import type { Fund, Paper, Summary } from '~/types/portfolio'
import type { GroupProblem } from '~/utils/grouped-table'
import { dayChangePct, groupHoldings, holdingsOf, totalsOf } from '~/utils/holdings'

/** As três leituras da Carteira. Cada uma pode faltar sem levar as outras. */
export interface HoldingsData {
  summary: Summary | null
  papers: Paper[]
  funds: Fund[]
}

const PARTS = {
  exchange: { label: 'Bolsa', owned: 'seus papéis da bolsa', total: 'os seus papéis da bolsa', verb: 'estão disponíveis', name: 'Os papéis da bolsa' },
  fixed_income: { label: 'Renda fixa', owned: 'sua renda fixa', total: 'a sua renda fixa', verb: 'está disponível', name: 'A renda fixa' },
  funds: { label: 'Fundos', owned: 'seus fundos', total: 'os seus fundos', verb: 'estão disponíveis', name: 'Os fundos' },
} as const
export type HoldingsPart = keyof typeof PARTS

/**
 * Tudo que a pessoa tem, para a Carteira. O total é a soma das linhas da tela, então ele fecha com
 * a lista também quando uma parte falha ou o preço do momento chega.
 */
export function useHoldings() {
  const exchange = usePortfolioSummary()
  const fixedIncome = usePortfolioFixedIncome()
  const funds = usePortfolioFunds()
  const sources = { exchange, fixed_income: fixedIncome, funds }
  const all = [exchange, fixedIncome, funds] as const

  const summary = computed(() => exchange.data.value?.summary ?? null)
  const live = useLivePortfolio(summary)

  const data = computed<HoldingsData>(() => ({
    summary: live.summary.value ?? summary.value,
    papers: fixedIncome.data.value?.papers ?? [],
    funds: funds.data.value?.funds ?? [],
  }))
  const rows = computed(() => holdingsOf({ positions: data.value.summary?.positions, papers: data.value.papers, funds: data.value.funds }))
  const groups = computed(() => groupHoldings(rows.value))
  const totals = computed(() => totalsOf(rows.value))
  const dayPct = computed(() => dayChangePct(data.value.summary, totals.value.value))

  const failedParts = computed(() => (Object.keys(PARTS) as HoldingsPart[]).filter(key => ['error', 'unavailable'].includes(sources[key].phase.value)))
  const problems = computed<GroupProblem[]>(() => failedParts.value.map((key) => {
    const { label, owned, verb, name } = PARTS[key]
    return sources[key].phase.value === 'unavailable'
      ? { key, label, status: 'Ainda não disponível', text: `${name} ainda não ${verb}.`, canRetry: false }
      : { key, label, status: 'Não carregou', text: `Não conseguimos carregar ${owned}. Seus dados estão salvos.`, canRetry: true }
  }))
  /** "O total não conta com os seus fundos, que não carregaram agora." */
  const missingFromTotal = computed(() => {
    if (!failedParts.value.length) return null
    const names = failedParts.value.map(key => PARTS[key].total)
    const plural = names.length > 1 || failedParts.value[0] !== 'fixed_income'
    const waiting = failedParts.value.every(key => sources[key].phase.value === 'unavailable')
    const why = waiting ? `ainda não ${plural ? 'estão disponíveis' : 'está disponível'}` : `não ${plural ? 'carregaram' : 'carregou'} agora`
    return `O total não conta com ${names.join(' nem com ')}, que ${why}.`
  })

  /** Sem nada em nenhuma parte que respondeu. */
  const isEmpty = computed(() => !rows.value.length && !data.value.summary)

  const phase = computed(() => {
    const phases = all.map(source => source.phase.value)
    if (phases.includes('loading')) return 'loading'
    if (!isEmpty.value) return 'ready'
    // Cópia vazia não decide: pode ser de antes da primeira importação.
    if (all.some(source => source.updating.value)) return 'loading'
    if (phases.includes('error')) return 'error'
    return exchange.phase.value === 'unavailable' ? 'unavailable' : 'ready'
  })

  const source: ApiData<HoldingsData> = {
    data,
    phase,
    dimmed: computed(() => false),
    updating: computed(() => all.some(item => item.updating.value)),
    updateFailed: computed(() => all.some(item => item.updateFailed.value)),
    copy: computed(() => all.map(item => item.copy.value).find(copy => copy !== null) ?? null),
    error: computed(() => all.map(item => item.error.value).find(error => error !== null) ?? null),
    refresh: async () => {
      await Promise.all(all.map(item => item.refresh()))
    },
  }

  return { source, summary, liveNote: live.note, rows, groups, totals, dayPct, problems, missingFromTotal, isEmpty, retry: (key: string) => sources[key as HoldingsPart].refresh() }
}

export type HoldingsView = ReturnType<typeof useHoldings>
