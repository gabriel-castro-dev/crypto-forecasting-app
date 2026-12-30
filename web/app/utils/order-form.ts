import type { Asset, AssetClass, Market } from '~/types/api'
import type { Executor, OrderPreviewIn, OrderType, Side } from '~/types/orders'
import { dayOf } from './br-format'
import { parseBrNumber } from './br-number'

/** Formulário de nova ordem. Os campos guardam o texto digitado; `readOrderForm` monta o pedido. */
export type OrderAsset = Pick<Asset, 'market' | 'symbol' | 'name' | 'asset_class'>

export interface OrderForm {
  executor: Executor
  asset: OrderAsset | null
  side: Side
  sizeBy: 'quantity' | 'amount'
  quantity: string
  amount: string
  priceType: OrderType
  limit: string
  validUntil: string
}

const DAY_MS = 86_400_000
const LIMIT_DAYS = 10
const LONGEST_DAYS = 90
const BIGGEST = 1_000_000_000

const daysFrom = (now: Date, days: number) => dayOf(new Date(now.getTime() + days * DAY_MS))
/** Dez dias; se cair em fim de semana, a sexta antes, porque a corretora só aceita dia de pregão. */
function suggestedValidity(now: Date): string {
  const day = daysFrom(now, LIMIT_DAYS)
  const weekday = new Date(`${day}T12:00:00Z`).getUTCDay()
  return daysFrom(now, LIMIT_DAYS - (weekday === 6 ? 1 : weekday === 0 ? 2 : 0))
}
export const validityRange = (now = new Date()) => ({ min: dayOf(now), max: daysFrom(now, LONGEST_DAYS) })

/** Pela URL chegam só mercado, código, lado e modo, nunca valores. */
export function formFromQuery(query: Record<string, unknown>, now = new Date()): OrderForm {
  return {
    executor: query.modo === 'preparar' && query.market !== 'crypto' ? 'prepared' : 'simulated',
    asset: null,
    side: query.side === 'sell' ? 'sell' : 'buy',
    sizeBy: 'quantity',
    quantity: '',
    amount: '',
    priceType: 'market',
    limit: '',
    validUntil: suggestedValidity(now),
  }
}

export function assetFromQuery(query: Record<string, unknown>): { market: Market, symbol: string } | null {
  const symbol = String(query.symbol ?? '').toUpperCase()
  if (!/^[A-Z0-9]{1,20}$/.test(symbol)) return null
  return { market: query.market === 'crypto' ? 'crypto' : 'b3', symbol }
}

/**
 * Tamanho inicial. Compra: um lote (100 ações, 1 cota ou BDR); em cripto, a pessoa diz quanto quer
 * usar, porque ninguém pensa em 0,0011 BTC. Venda: 1, só até o resumo dizer quanto ela tem.
 */
export function startingSize(assetClass: AssetClass, side: Side): Pick<OrderForm, 'sizeBy' | 'quantity' | 'amount'> {
  if (side === 'sell') return { sizeBy: 'quantity', quantity: '1', amount: '' }
  if (assetClass === 'crypto') return { sizeBy: 'amount', quantity: '', amount: '' }
  return { sizeBy: 'quantity', quantity: assetClass === 'stock' ? '100' : '1', amount: '' }
}

type FieldName = 'quantity' | 'amount' | 'limit' | 'validUntil'
export interface OrderFormReading {
  body: OrderPreviewIn | null
  errors: Partial<Record<FieldName, string>>
  /** O que falta para haver resumo. */
  missing: string | null
}

const round = (value: number, decimals: number) => Number(value.toFixed(decimals))

export function readOrderForm(form: OrderForm, now = new Date()): OrderFormReading {
  const errors: OrderFormReading['errors'] = {}
  let missing: string | null = null

  /** Vazio é "falta preencher"; preenchido errado é erro no campo. */
  function read(field: FieldName, text: string, ask: string, wrong: string, min = 0): number | null {
    if (!text.trim()) {
      missing ??= ask
      return null
    }
    const value = parseBrNumber(text)
    if (value === null || value <= 0 || value < min) errors[field] = wrong
    else if (value > BIGGEST) errors[field] = 'Este número é grande demais.'
    else return value
    return null
  }

  const { asset } = form
  if (!asset) missing = 'Escolha o ativo para ver o resumo.'

  const crypto = asset?.market === 'crypto'
  let quantity: number | null = null
  let amount: number | null = null
  if (form.sizeBy === 'quantity') {
    quantity = read('quantity', form.quantity, 'Informe a quantidade para ver o resumo.', 'Informe uma quantidade maior que zero.')
    if (quantity !== null && !crypto && !Number.isInteger(quantity)) {
      errors.quantity = 'Informe uma quantidade inteira.'
      quantity = null
    }
  } else {
    amount = read('amount', form.amount, 'Informe o valor para ver o resumo.', crypto ? 'Informe ao menos US$ 1,00.' : 'Informe ao menos R$ 1,00.', 1)
  }

  let limit: number | null = null
  if (form.priceType === 'limit') {
    limit = read('limit', form.limit, 'Informe o limite para ver o resumo.', 'Informe um preço, como 38,00.')
    const { min, max } = validityRange(now)
    if (!/^\d{4}-\d{2}-\d{2}$/.test(form.validUntil)) errors.validUntil = 'Informe a data.'
    else if (form.validUntil < min) errors.validUntil = 'Esta data já passou.'
    else if (form.validUntil > max) errors.validUntil = `Escolha até ${LONGEST_DAYS} dias.`
  }

  if (!asset || missing || Object.keys(errors).length) return { body: null, errors, missing }
  return {
    errors,
    missing,
    body: {
      executor: crypto ? 'simulated' : form.executor,
      market: asset.market,
      symbol: asset.symbol,
      side: form.side,
      order_type: form.priceType,
      ...(quantity === null ? { amount: round(amount!, 2) } : { quantity: round(quantity, 8) }),
      ...(limit === null ? {} : { limit_price: round(limit, 8), valid_until: form.validUntil }),
    },
  }
}
