import type { NewsHighlights } from '~/types/news'
import type { Income, PortfolioSignal, Summary } from '~/types/portfolio'
import { assetPath } from './assets'
import { formatDay, formatMoney } from './br-format'
import { formatNumber } from './format'
import { newsDate } from './news'
import { incomeAmounts, INCOME_LABEL } from './portfolio'
import { fullDate, isInEffect, mayAffectLabel, type RuleChange } from './rule-changes'
import type { TextPart } from './text-parts'

export interface ChangeItem {
  /** O ativo do item. Em mudança de regra, o `id` do aviso: ela não tira a vez de nenhum ativo. */
  symbol: string
  /** Outros ativos da pessoa no mesmo item: PETR3, no fato relevante de PETR4. */
  also?: string[]
  icon: string
  title: string
  detail: TextPart[]
  to: string
}

const MAX_ITEMS = 3
/** O ativo que mais pesou só entra se mexeu mais que isto na carteira, em pontos. */
const RELEVANT_PCT = 0.1
const HORIZON: Record<number, string> = { 5: '1 semana', 21: '1 mês', 63: '3 meses' }

function paidItem(row: Income, now: Date): ChangeItem {
  const { main, unknownTax } = incomeAmounts(row)
  return {
    symbol: row.symbol,
    icon: 'i-ph-coins-bold',
    title: `${row.symbol} pagou ${INCOME_LABEL[row.kind] === 'JCP' ? 'JCP' : INCOME_LABEL[row.kind].toLowerCase()}`,
    detail: ['Você recebeu ', { money: main }, unknownTax ? ' antes do imposto' : '', ` em ${formatDay(row.payment_date ?? '', now)}.`],
    to: '/carteira?aba=proventos',
  }
}

function heaviestItem(summary: Summary, news: NewsHighlights | null): ChangeItem | null {
  const [top] = summary.positions
    .filter(p => p.day_contribution && p.day_change_pct)
    .sort((a, b) => Math.abs(b.day_contribution!) - Math.abs(a.day_contribution!))
  if (!top || Math.abs(top.day_contribution!) / summary.total * 100 <= RELEVANT_PCT) return null
  const rose = top.day_change_pct! > 0
  // Variação forte com texto do período, no mesmo pregão que a tela mostra.
  const hasTexts = top.market === 'b3' && news?.moves.some(move =>
    move.symbol === top.symbol && move.session_date === summary.session_date && move.items_count > 0)
  return {
    symbol: top.symbol,
    icon: rose ? 'i-ph-arrow-up-right-bold' : 'i-ph-arrow-down-right-bold',
    title: `${top.symbol} ${rose ? 'subiu' : 'caiu'} ${formatNumber(Math.abs(top.day_change_pct!))}%`,
    detail: ['Foi o que mais pesou no dia: ', { money: top.day_contribution!, sign: true }, ' na sua carteira.', ...(hasTexts ? [' Veja o que saiu nesse dia.'] : [])],
    to: assetPath(top.market, top.symbol) + (hasTexts ? '#por-que-mexeu' : ''),
  }
}

function ruleItem({ change, symbols }: { change: RuleChange, symbols: string[] }, now: Date): ChangeItem {
  return {
    symbol: change.id,
    icon: 'i-ph-bank-bold',
    title: change.title,
    detail: [`Regra nova ${isInEffect(change, now) ? 'desde' : 'em'} ${fullDate(change.effective_date)}. ${mayAffectLabel(symbols)}.`],
    to: `/mudancas/${change.id}`,
  }
}

/** Um fato relevante só: o do ativo com maior peso que ainda não está na lista. */
function materialFactItem(summary: Summary, news: NewsHighlights | null, listed: ReadonlySet<string>, now: Date): ChangeItem | null {
  const weights = new Map(summary.positions.map(position => [position.symbol, position.weight_pct ?? 0]))
  // O mesmo documento vem uma vez para cada ativo da empresa.
  const documents = new Map<number, NewsHighlights['material_facts']>()
  for (const fact of news?.material_facts ?? []) documents.set(fact.news_id, [...(documents.get(fact.news_id) ?? []), fact])
  const [chosen] = [...documents.values()]
    .map(facts => facts.toSorted((a, b) => (weights.get(b.symbol) ?? 0) - (weights.get(a.symbol) ?? 0)))
    .filter(facts => !facts.some(fact => listed.has(fact.symbol)))
    .sort((a, b) => (weights.get(b[0]!.symbol) ?? 0) - (weights.get(a[0]!.symbol) ?? 0))
  if (!chosen) return null
  const [{ symbol }, ...others] = chosen as [typeof chosen[number], ...typeof chosen]
  const also = others.map(fact => fact.symbol)
  const names = new Intl.ListFormat('pt-BR').format([symbol, ...also])
  return {
    symbol,
    also,
    icon: 'i-ph-file-text-bold',
    title: `${names} ${also.length ? 'publicaram' : 'publicou'} um fato relevante`,
    detail: [`Documento oficial de ${newsDate(chosen[0]!, now)}.`],
    to: `${assetPath('b3', symbol)}#noticias`,
  }
}

/** Só preço fora da faixa e mudança de risco; força relativa fica na página do ativo. */
function signalItem(signal: PortfolioSignal): ChangeItem | null {
  const base = { symbol: signal.symbol, to: assetPath('b3', signal.symbol) }
  const { lower, upper, price } = signal.reason_values
  const range = signal.is_fallback ? 'faixa histórica' : 'faixa provável'
  const horizon = HORIZON[signal.horizon_sessions] ?? `${signal.horizon_sessions} pregões`
  switch (signal.kind) {
    case 'above_range':
    case 'below_range': {
      const above = signal.kind === 'above_range'
      const limit = above ? upper : lower
      if (limit === undefined || price === undefined) return null
      return {
        ...base,
        icon: above ? 'i-ph-arrow-up-right-bold' : 'i-ph-arrow-down-right-bold',
        title: `${signal.symbol} ficou ${above ? 'acima' : 'abaixo'} da ${range}`,
        detail: [`A faixa de ${horizon} ia ${above ? 'até' : 'a partir de'} ${formatMoney(limit)}; fechou em ${formatMoney(price)}.`],
      }
    }
    case 'risk_up':
    case 'risk_down': {
      const up = signal.kind === 'risk_up'
      return {
        ...base,
        icon: 'i-ph-pulse-bold',
        title: `O risco de ${signal.symbol} ${up ? 'subiu' : 'caiu'}`,
        detail: [`O preço deve oscilar ${up ? 'mais' : 'menos'} que o normal nas próximas semanas.`],
      }
    }
    default:
      return null
  }
}

/**
 * "O que mudou no seu dinheiro": até 3 itens, sem repetir ativo (Design.md, seção 2).
 * A API não diz quando um provento foi anunciado, então aqui só entram os pagos desde o último
 * pregão; os anunciados estão em "Você vai receber".
 */
export function whatChanged(input: {
  summary: Summary
  received: readonly Income[]
  signals: readonly PortfolioSignal[]
  /** `null` quando as notícias não estão disponíveis. */
  news?: NewsHighlights | null
  /** De `ruleChangeForHome`. */
  ruleChange?: { change: RuleChange, symbols: string[] } | null
  now?: Date
}): ChangeItem[] {
  const { summary, received, signals, news = null, ruleChange = null, now = new Date() } = input
  const session = summary.session_date
  const items: ChangeItem[] = []
  const listed = new Set<string>()
  const add = (item: ChangeItem | null) => {
    if (!item || items.length >= MAX_ITEMS || listed.has(item.symbol)) return
    items.push(item)
    for (const symbol of [item.symbol, ...(item.also ?? [])]) listed.add(symbol)
  }

  // A ordem decide quem entra.
  received.filter(row => session && row.payment_date && row.payment_date >= session).forEach(row => add(paidItem(row, now)))
  const heaviest = heaviestItem(summary, news)
  add(heaviest)
  if (ruleChange) add(ruleItem(ruleChange, now))
  add(materialFactItem(summary, news, listed, now))
  signals.filter(signal => signal.is_new).forEach(signal => add(signalItem(signal)))

  // Na tela, o que mais pesou no dia vem primeiro.
  return items.sort((a, b) => Number(b === heaviest) - Number(a === heaviest))
}
