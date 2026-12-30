import * as z from 'zod'
import type { Order } from '~/types/orders'
import { unwrapApiError } from './api-errors'
import { dayOf } from './br-format'
import { parseBrNumber, toInputNumber } from './br-number'

/** "Já executei": o que a nota da corretora diz. */
export interface ExecutedState { quantity: string, price: string, date: string, costs: string }

/** Abre com o que foi preparado. A preço do momento, o preço vem vazio: só a nota sabe. */
export function executedFrom(order: Order, now = new Date()): ExecutedState {
  return {
    quantity: toInputNumber(order.quantity),
    price: order.limit_price == null ? '' : toInputNumber(order.limit_price, 2),
    date: dayOf(now),
    costs: '',
  }
}

export function executedSchema(order: Order, now = new Date()) {
  const [first, today] = [dayOf(order.confirmed_at), dayOf(now)]
  return z.object({
    quantity: z.string()
      .refine((text) => {
        const value = parseBrNumber(text)
        return value !== null && value > 0 && Number.isInteger(value)
      }, 'Informe uma quantidade inteira, maior que zero.')
      .refine(text => (parseBrNumber(text) ?? 0) <= 1_000_000_000, 'Este número é grande demais.'),
    price: z.string().refine((text) => {
      const value = parseBrNumber(text)
      return value !== null && value > 0 && value <= 1_000_000_000
    }, 'Informe o preço da nota, como 38,00.'),
    date: z.string()
      .refine(day => /^\d{4}-\d{2}-\d{2}$/.test(day), 'Informe a data.')
      .refine(day => day <= today, 'A data não pode ser no futuro.')
      .refine(day => day >= first, 'A data não pode ser antes de você preparar a ordem.'),
    costs: z.string().refine(text => !text.trim() || parseBrNumber(text) !== null, 'Confira as taxas, como 4,90.'),
  })
}

export function toExecuted(state: ExecutedState) {
  const costs = parseBrNumber(state.costs)
  return {
    quantity: parseBrNumber(state.quantity)!,
    price: Number(parseBrNumber(state.price)!.toFixed(8)),
    date: state.date,
    // Sem taxas, o servidor estima.
    ...(costs === null ? {} : { costs: Number(costs.toFixed(2)) }),
  }
}

/** A data do negócio igual que a B3 já trouxe, quando a recusa é essa dúvida. */
export function possibleDuplicate(error: unknown): string | null {
  const body = unwrapApiError(error)?.details as { code?: string | null, trade_date?: string | null } | undefined
  return body?.code === 'possible_duplicate' ? body.trade_date ?? null : null
}
