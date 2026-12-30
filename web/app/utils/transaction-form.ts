import * as z from 'zod'
import type { Transaction, TransactionIn } from '~/types/portfolio'
import type { PickedAsset } from './assets'
import { dayOf } from './br-format'
import { parseBrNumber, toInputNumber } from './br-number'

/** O formulário lança só estas três operações; eventos da empresa vêm pelo arquivo da B3. */
export type EntryKind = 'buy' | 'sell' | 'initial_position'

export interface EntryState {
  kind: EntryKind
  asset: PickedAsset | null
  quantity: string
  price: string
  date: string
  costs: string
}

export function emptyEntry(now = new Date()): EntryState {
  return { kind: 'buy', asset: null, quantity: '', price: '', date: dayOf(now), costs: '' }
}

export function isEditable(row: Transaction): boolean {
  return !!row.symbol && ['buy', 'sell', 'initial_position'].includes(row.kind)
}

export function entryFrom(row: Transaction, asset: PickedAsset): EntryState {
  return {
    kind: row.kind as EntryKind,
    asset,
    quantity: toInputNumber(row.quantity),
    price: row.price == null ? '' : toInputNumber(row.price, 2),
    date: row.trade_date,
    costs: row.costs ? toInputNumber(row.costs, 2) : '',
  }
}

const isPositive = (text: string) => (parseBrNumber(text) ?? 0) > 0
const isAmount = (text: string) => parseBrNumber(text) !== null

export function entrySchema(kind: EntryKind, today: string) {
  const already = kind === 'initial_position'
  return z.object({
    asset: z.custom<PickedAsset | null>(value => !!value, 'Escolha o ativo.'),
    quantity: z.string().refine(isPositive, 'Informe a quantidade, maior que zero.'),
    price: z.string().refine(
      text => (already && !text.trim()) || isAmount(text),
      already ? 'Confira o preço médio, como 31,80.' : 'Informe o preço por unidade, como 31,80.',
    ),
    date: already
      ? z.string()
      : z.string()
          .refine(day => /^\d{4}-\d{2}-\d{2}$/.test(day) && day >= '1990-01-01', 'Informe a data.')
          .refine(day => day <= today, 'A data não pode ser no futuro.'),
    costs: z.string().refine(text => !text.trim() || isAmount(text), 'Confira as taxas, como 4,90.'),
  })
}

/** Total da operação: a taxa encarece a compra e diminui o que entra na venda. */
export function entryTotal(state: Pick<EntryState, 'kind' | 'quantity' | 'price' | 'costs'>): number | null {
  const [quantity, price] = [parseBrNumber(state.quantity), parseBrNumber(state.price)]
  if (!quantity || price === null) return null
  const costs = parseBrNumber(state.costs) ?? 0
  return quantity * price + (state.kind === 'sell' ? -costs : costs)
}

/** `keepDate`: ao corrigir uma posição informada, o dia dela continua o mesmo. */
export function toTransaction(state: EntryState, keepDate = false): TransactionIn {
  const already = state.kind === 'initial_position'
  return {
    market: 'b3',
    symbol: state.asset!.symbol,
    kind: state.kind,
    quantity: parseBrNumber(state.quantity)!,
    price: parseBrNumber(state.price),
    costs: parseBrNumber(state.costs) ?? 0,
    trade_date: already && !keepDate ? null : state.date,
  }
}
