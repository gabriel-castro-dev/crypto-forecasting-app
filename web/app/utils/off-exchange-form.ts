import * as z from 'zod'
import type { Indexer, PaperKind } from '~/types/portfolio'
import { dayOf } from './br-format'
import { parseBrNumber } from './br-number'
import { rateProblem } from './paper-form'

/** Formulários de renda fixa e de fundo. As regras repetem as da API para a pessoa não esperar o envio. */
const isPositive = (text: string) => (parseBrNumber(text) ?? 0) > 0

const amount = z.string().refine(isPositive, 'Informe o valor, como 1.500,00.')
const pastDay = (today: string) => z.string()
  .refine(day => /^\d{4}-\d{2}-\d{2}$/.test(day) && day >= '1990-01-01', 'Informe a data.')
  .refine(day => day <= today, 'A data não pode ser no futuro.')

export interface PaperState {
  kind: PaperKind
  issuer: string
  /** Nome do título do Tesouro: "Tesouro Selic 2029". */
  bond: string
  amount: string
  date: string
  maturity: string
  indexer: Indexer
  rate: string
}

export function emptyPaper(now = new Date()): PaperState {
  return { kind: 'cdb', issuer: '', bond: '', amount: '', date: dayOf(now), maturity: '', indexer: 'cdi', rate: '' }
}

export function paperSchema(today: string) {
  return z.object({
    kind: z.string(),
    issuer: z.string(),
    bond: z.string(),
    amount,
    date: pastDay(today),
    maturity: z.string(),
    indexer: z.string(),
    rate: z.string(),
  }).superRefine((state, context) => {
    const add = (path: string, message: string) => context.addIssue({ code: 'custom', path: [path], message })
    if (state.kind === 'treasury') {
      if (!/^[A-Za-z0-9][\w +./-]{2,59}$/.test(state.bond.trim())) add('bond', 'Escreva o nome do título, como Tesouro Selic 2029.')
    } else if (!state.issuer.trim()) {
      add('issuer', 'Informe o banco ou a empresa.')
    }
    if (state.maturity && state.maturity <= state.date) add('maturity', 'O vencimento vem depois da aplicação.')
    const wrong = rateProblem({ indexer: state.indexer as Indexer, rate: state.rate })
    if (wrong) add('rate', wrong)
  })
}

export type MovementKind = 'application' | 'redemption' | 'interest'
export interface MovementState {
  kind: MovementKind
  amount: string
  date: string
  /** Resgate: tudo ou uma parte, que precisa da quantidade. */
  part: 'all' | 'some'
  quantity: string
}

export function emptyMovement(kind: MovementKind = 'application', now = new Date()): MovementState {
  return { kind, amount: '', date: dayOf(now), part: 'all', quantity: '' }
}

export function movementSchema(state: Pick<MovementState, 'kind' | 'part'>, today: string) {
  const needsQuantity = state.kind === 'redemption' && state.part === 'some'
  return z.object({
    amount,
    date: pastDay(today),
    quantity: needsQuantity ? z.string().refine(isPositive, 'Informe a quantidade resgatada. Está no comprovante.') : z.string(),
  })
}

/** Fundo escolhido na busca da CVM. */
export interface PickedFund { cnpj: string, name: string }

export function fundSchema(today: string) {
  return z.object({
    fund: z.custom<PickedFund | null>(value => !!value, 'Escolha o fundo.'),
    amount,
    date: pastDay(today),
  })
}
