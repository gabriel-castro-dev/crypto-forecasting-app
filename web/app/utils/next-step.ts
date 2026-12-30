import type { Difference, MissingSplit, Summary, Unrecognized } from '~/types/portfolio'
import { dayOf } from './br-format'
import { isEmptyPortfolio } from './portfolio'
import { splitId } from './splits'

export type NextStep
  = | { kind: 'start' }
    | { kind: 'sales', month: string, deadline: string }
    | { kind: 'unrecognized', items: Unrecognized[] }
    | { kind: 'split', items: MissingSplit[] }
    | { kind: 'difference', items: Difference[] }
    | { kind: 'outdated', since: string }

export const OUTDATED_AFTER_DAYS = 45
const DAY_MS = 86_400_000

interface Pending {
  /** `null` quando a pessoa ainda não tem carteira. */
  summary: Summary | null
  /** Até quando "Não mudou" esconde a pergunta (ISO). */
  unchangedUntil?: string | null
  /** Mês de vendas que a pessoa marcou com "Já resolvi". */
  salesResolved?: string | null
  /** Desdobramentos que a pessoa marcou com "Já está certo". */
  splitsSettled?: readonly string[]
  now?: Date
}

/** Tudo que a carteira de bolsa espera da pessoa, na ordem do Design.md, seção 6. */
export function pendingSteps(input: Pending): NextStep[] {
  const { summary, unchangedUntil = null, salesResolved = null, splitsSettled = [], now = new Date() } = input
  if (!summary || isEmptyPortfolio(summary)) return [{ kind: 'start' }]

  const steps: NextStep[] = []
  const { unrecognized, differences, missing_splits: missing = [], sales_deadline: due } = summary.open_issues
  // A cópia do aparelho pode ser de antes do prazo.
  if (due && due.month !== salesResolved && due.deadline >= dayOf(now)) steps.push({ kind: 'sales', ...due })
  if (unrecognized.length) steps.push({ kind: 'unrecognized', items: unrecognized })
  // Antes da quantidade que não bate: costuma ser a causa dela.
  const splits = missing.filter(split => !splitsSettled.includes(splitId(split)))
  if (splits.length) steps.push({ kind: 'split', items: splits })
  if (differences.length) steps.push({ kind: 'difference', items: differences })

  // Ordem executada vira lançamento, então a última data já conta com ela.
  const last = summary.last_transaction_date
  const asked = unchangedUntil !== null && Date.parse(unchangedUntil) > now.getTime()
  if (last && !asked && (Date.parse(dayOf(now)) - Date.parse(last)) / DAY_MS > OUTDATED_AFTER_DAYS) {
    steps.push({ kind: 'outdated', since: last })
  }
  return steps
}

/** Só o primeiro. */
export function nextStep(input: Pending): NextStep | null {
  return pendingSteps(input)[0] ?? null
}

const MONTHS = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']

/** `novembro`; com ano quando não é o corrente: `novembro de 2025`. */
export function monthName(day: string, now = new Date()): string {
  const [year, month] = day.split('-')
  const name = MONTHS[Number(month) - 1] ?? ''
  return year === dayOf(now).slice(0, 4) ? name : `${name} de ${year}`
}
