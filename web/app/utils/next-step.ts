import type { components } from '~/types/openapi'
import type { Difference, MissingSplit, Summary, Unrecognized } from '~/types/portfolio'
import { dayOf } from './br-format'
import { isEmptyPortfolio } from './portfolio'
import { splitId } from './splits'

/**
 * Ordem preparada, como vem de `GET /orders`: `handed_off` ainda vale; `expired` venceu e só é
 * perguntada enquanto `needs_answer` for verdade.
 */
export type OrderToAnswer = Pick<components['schemas']['OrderOut'],
  'id' | 'state' | 'needs_answer' | 'side' | 'symbol' | 'quantity' | 'limit_price' | 'confirmed_at'>

export type NextStep
  = | { kind: 'start' }
    | { kind: 'order', order: OrderToAnswer }
    | { kind: 'expired-order', order: OrderToAnswer }
    | { kind: 'sales', month: string, deadline: string }
    | { kind: 'unrecognized', items: Unrecognized[] }
    | { kind: 'split', items: MissingSplit[] }
    | { kind: 'difference', items: Difference[] }
    | { kind: 'outdated', since: string }

export const OUTDATED_AFTER_DAYS = 45
const DAY_MS = 86_400_000

/** O único próximo passo do Início: o primeiro que for verdade (Design.md, seção 2). */
export function nextStep(input: {
  /** `null` quando a pessoa ainda não tem carteira. */
  summary: Summary | null
  orders?: readonly OrderToAnswer[]
  /** Até quando "Não mudou" esconde a pergunta (ISO). */
  unchangedUntil?: string | null
  /** Mês de vendas que a pessoa marcou com "Já resolvi". */
  salesResolved?: string | null
  /** Desdobramentos que a pessoa marcou com "Já está certo". */
  splitsSettled?: readonly string[]
  now?: Date
}): NextStep | null {
  const { summary, orders = [], unchangedUntil = null, salesResolved = null, splitsSettled = [], now = new Date() } = input
  if (!summary || isEmptyPortfolio(summary)) return { kind: 'start' }

  const waiting = orders.find(order => order.state === 'handed_off' && order.needs_answer)
  if (waiting) return { kind: 'order', order: waiting }
  const expired = orders.find(order => order.state === 'expired' && order.needs_answer)
  if (expired) return { kind: 'expired-order', order: expired }

  const { unrecognized, differences, missing_splits: missing = [], sales_deadline: due } = summary.open_issues
  // A cópia do aparelho pode ser de antes do prazo.
  if (due && due.month !== salesResolved && due.deadline >= dayOf(now)) return { kind: 'sales', ...due }
  if (unrecognized.length) return { kind: 'unrecognized', items: unrecognized }
  // Antes da quantidade que não bate: costuma ser a causa dela.
  const splits = missing.filter(split => !splitsSettled.includes(splitId(split)))
  if (splits.length) return { kind: 'split', items: splits }
  if (differences.length) return { kind: 'difference', items: differences }

  // Ordem executada vira lançamento, então a última data já conta com ela.
  const last = summary.last_transaction_date
  const asked = unchangedUntil !== null && Date.parse(unchangedUntil) > now.getTime()
  if (last && !asked && (Date.parse(dayOf(now)) - Date.parse(last)) / DAY_MS > OUTDATED_AFTER_DAYS) {
    return { kind: 'outdated', since: last }
  }
  return null
}

const MONTHS = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']

/** `novembro`; com ano quando não é o corrente: `novembro de 2025`. */
export function monthName(day: string, now = new Date()): string {
  const [year, month] = day.split('-')
  const name = MONTHS[Number(month) - 1] ?? ''
  return year === dayOf(now).slice(0, 4) ? name : `${name} de ${year}`
}
