import type { MissingSplit, NewTransactionIn } from '~/types/portfolio'

/** "Já está certo" no aviso de desdobramento: de quem e quais, só neste aparelho. */
export const SPLITS_SETTLED_KEY = 'ic:splits-settled'
export const splitId = (split: MissingSplit) => `${split.symbol}@${split.ex_date}`

export const SPLIT_NOUN: Record<MissingSplit['kind'], string> = {
  split: 'um desdobramento',
  reverse_split: 'um grupamento',
  bonus: 'uma bonificação',
}

/** O lançamento que falta. Grupamento que não deixou unidade inteira vira um ajuste que zera o ativo. */
export function splitEntry(split: MissingSplit): Omit<NewTransactionIn, 'idempotency_key'> {
  const leftNothing = split.entry_quantity === 0
  return {
    market: 'b3',
    symbol: split.symbol,
    kind: leftNothing ? 'adjustment' : split.kind,
    quantity: leftNothing ? -split.quantity_before : split.entry_quantity,
    costs: 0,
    trade_date: split.ex_date,
  }
}
