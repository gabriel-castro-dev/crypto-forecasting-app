import type { Income, PortfolioSignal, Summary } from '~/types/portfolio'
import { assetPath } from './assets'
import { formatDay, formatMoney } from './br-format'
import { formatNumber } from './format'
import { incomeAmounts, INCOME_LABEL } from './portfolio'
import type { TextPart } from './text-parts'

export interface ChangeItem {
  symbol: string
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
    icon: 'i-lucide-coins',
    title: `${row.symbol} pagou ${INCOME_LABEL[row.kind] === 'JCP' ? 'JCP' : INCOME_LABEL[row.kind].toLowerCase()}`,
    detail: ['Você recebeu ', { money: main }, unknownTax ? ' antes do imposto' : '', ` em ${formatDay(row.payment_date ?? '', now)}.`],
    to: '/carteira?aba=proventos',
  }
}

function heaviestItem(summary: Summary): ChangeItem | null {
  const [top] = summary.positions
    .filter(p => p.day_contribution && p.day_change_pct)
    .sort((a, b) => Math.abs(b.day_contribution!) - Math.abs(a.day_contribution!))
  if (!top || Math.abs(top.day_contribution!) / summary.total * 100 <= RELEVANT_PCT) return null
  const rose = top.day_change_pct! > 0
  return {
    symbol: top.symbol,
    icon: rose ? 'i-lucide-arrow-up-right' : 'i-lucide-arrow-down-right',
    title: `${top.symbol} ${rose ? 'subiu' : 'caiu'} ${formatNumber(Math.abs(top.day_change_pct!))}%`,
    detail: ['Foi o que mais pesou no dia: ', { money: top.day_contribution!, sign: true }, ' na sua carteira.'],
    to: assetPath(top.market, top.symbol),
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
        icon: above ? 'i-lucide-arrow-up-right' : 'i-lucide-arrow-down-right',
        title: `${signal.symbol} ficou ${above ? 'acima' : 'abaixo'} da ${range}`,
        detail: [`A faixa de ${horizon} ia ${above ? 'até' : 'a partir de'} ${formatMoney(limit)}; fechou em ${formatMoney(price)}.`],
      }
    }
    case 'risk_up':
    case 'risk_down': {
      const up = signal.kind === 'risk_up'
      return {
        ...base,
        icon: 'i-lucide-activity',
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
  now?: Date
}): ChangeItem[] {
  const { summary, received, signals, now = new Date() } = input
  const session = summary.session_date
  const candidates = [
    ...received.filter(row => session && row.payment_date && row.payment_date >= session).map(row => paidItem(row, now)),
    heaviestItem(summary),
    ...signals.filter(signal => signal.is_new).map(signalItem),
  ]
  const items: ChangeItem[] = []
  for (const item of candidates) {
    if (item && items.length < MAX_ITEMS && !items.some(chosen => chosen.symbol === item.symbol)) items.push(item)
  }
  return items
}
