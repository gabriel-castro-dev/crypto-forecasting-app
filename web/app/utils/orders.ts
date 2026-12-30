import type { AssetClass, Market } from '~/types/api'
import type { Executor, Order, OrderState, Side } from '~/types/orders'
import { currencyOf, dayOf, formatDay, formatMoney, formatTime } from './br-format'
import { formatUnits } from './br-number'

/** Textos das ordens (Design.md, seções 8 e 10). Tudo puro: "agora" entra por parâmetro. */

const VERB: Record<Side, string> = { buy: 'Comprar', sell: 'Vender' }
const NOUN: Record<Side, string> = { buy: 'Compra', sell: 'Venda' }

/** `Comprar 100`. O código vem depois, em um elemento com `translate="no"`. */
export const orderAction = (order: { side: Side, quantity: number }) => `${VERB[order.side]} ${formatUnits(order.quantity)}`
/** `Compra de 100`. */
export const orderNoun = (order: { side: Side, quantity: number }) => `${NOUN[order.side]} de ${formatUnits(order.quantity)}`
export const sideVerb = (side: Side) => VERB[side]

export const STATE_LOOK: Record<OrderState, { label: string, icon: string }> = {
  draft: { label: 'Rascunho', icon: 'i-ph-pencil-simple-bold' },
  confirmed: { label: 'Aguardando', icon: 'i-ph-hourglass-bold' },
  pending: { label: 'Aguardando', icon: 'i-ph-hourglass-bold' },
  handed_off: { label: 'Falta executar', icon: 'i-ph-clipboard-text-bold' },
  filled: { label: 'Executada', icon: 'i-ph-check-bold' },
  partially_filled: { label: 'Executada em parte', icon: 'i-ph-check-bold' },
  cancelled: { label: 'Cancelada', icon: 'i-ph-x-bold' },
  rejected: { label: 'Recusada', icon: 'i-ph-x-bold' },
  expired: { label: 'Venceu', icon: 'i-ph-clock-bold' },
  unknown: { label: 'Conferindo com a corretora', icon: 'i-ph-arrows-clockwise-bold' },
}

const EVENT_LABEL: Record<string, string> = {
  confirmed: 'Confirmada',
  pending: 'Aguardando o preço',
  handed_off: 'Pronta para a corretora',
  cancel_requested: 'Cancelamento pedido',
  not_executed: 'Você disse que não executou',
}
export const eventLabel = (event: string) => EVENT_LABEL[event] ?? STATE_LOOK[event as OrderState]?.label ?? event

const UNIT: Record<AssetClass, { many: string, each: string }> = {
  stock: { many: 'Quantas ações', each: 'ação' },
  fii: { many: 'Quantas cotas', each: 'cota' },
  etf: { many: 'Quantas cotas', each: 'cota' },
  bdr: { many: 'Quantos BDRs', each: 'BDR' },
  crypto: { many: 'Quanto', each: 'unidade' },
}
export const unitOf = (assetClass: AssetClass | undefined) => (assetClass ? UNIT[assetClass] : { many: 'Quantidade', each: 'unidade' })

export const orderPrice = (order: { currency: string }, value: number | null | undefined) => formatMoney(value, { currency: currencyOf(order.currency) })

// ---------- Quando executa ----------

/** `10h`, `10h30`. */
function hourOf(at: string): string {
  const [hour = '', minute = ''] = formatTime(at).split(':')
  return `${Number(hour)}h${minute === '00' ? '' : minute}`
}

function dayWord(at: string, now: Date): string {
  const days = Math.round((Date.parse(dayOf(at)) - Date.parse(dayOf(now))) / 86_400_000)
  return days === 0 ? 'hoje' : days === 1 ? 'amanhã' : ''
}

/** `hoje, 30/12` · `amanhã, 31/12` · `04/01/2027`. */
function namedDay(at: string, now: Date): string {
  const word = dayWord(at, now)
  return `${word ? `${word}, ` : ''}${formatDay(at, now)}`
}

/** `na abertura de hoje, 30/12, às 10h`; em cripto, `hoje, 30/12, às 21h`: o dia vira às 00:00 UTC. */
export function whenExecutes(market: Market, at: string, now = new Date()): string {
  if (market === 'b3') return `na abertura de ${namedDay(at, now)}, às ${hourOf(at)}`
  return `${dayWord(at, now) ? '' : 'em '}${namedDay(at, now)}, às ${hourOf(at)}`
}

/** `até R$ 22,00` na compra, `a partir de R$ 22,00` na venda. */
export function limitText(order: Pick<Order, 'side' | 'limit_price' | 'currency'>): string {
  return `${order.side === 'buy' ? 'até' : 'a partir de'} ${orderPrice(order, order.limit_price)}`
}

const REJECTED_SHORT = { insufficient_balance: 'faltou saldo', insufficient_quantity: 'faltaram unidades', split: 'o ativo desdobrou ou agrupou' } as const

const sentence = (text: string) => `${text.charAt(0).toUpperCase()}${text.slice(1)}`

/** `Até R$ 22,00 cada`; sem limite, `A preço do momento`. */
export function priceLine(order: Pick<Order, 'side' | 'limit_price' | 'currency'>): string {
  return order.limit_price == null ? 'A preço do momento' : `${sentence(limitText(order))} cada`
}

/**
 * Segunda linha da ordem na lista. O dia está no quadradinho (`orderDay`) e a situação à direita,
 * então aqui fica só o preço ou o que falta acontecer.
 */
export function orderLine(order: Order, now = new Date()): string {
  if (order.cancel_requested) return 'Cancelamento pedido. A resposta vem com os próximos preços.'
  switch (order.state) {
    case 'pending':
    case 'confirmed':
      if (order.order_type === 'limit') return `${priceLine(order)}, vale até ${formatDay(order.valid_until, now)}`
      if (!order.executes_at) return priceLine(order)
      return Date.parse(order.executes_at) <= now.getTime()
        ? `Esperando os preços de ${formatDay(order.executes_at, now)}`
        : `Executa ${whenExecutes(order.market, order.executes_at, now)}`
    case 'filled':
      return `A ${orderPrice(order, order.executed_price)} cada`
    case 'partially_filled':
      return `${formatUnits(order.executed_quantity ?? 0)} de ${formatUnits(order.quantity)}, a ${orderPrice(order, order.executed_price)} cada`
    case 'rejected':
      return order.reject_reason ? sentence(REJECTED_SHORT[order.reject_reason]) : priceLine(order)
    default:
      return priceLine(order)
  }
}

/** Dia que importa: o da execução, o do vencimento ou o da confirmação. */
export function orderDay(order: Order): string {
  if (order.executed_on) return order.executed_on
  return order.state === 'expired' ? order.valid_until : dayOf(order.confirmed_at)
}

/** Fora da lista não há quadradinho: a frase leva o dia. `11/12, a R$ 42,10 cada`. */
export function orderSummaryLine(order: Order, now = new Date()): string {
  const line = orderLine(order, now)
  const day = formatDay(orderDay(order), now)
  return order.state === 'expired' ? `Venceu em ${day}. ${line}.` : `${day}. ${line}.`
}

const REJECTED_LONG = {
  insufficient_balance: 'Na hora de executar, o saldo simulado não era suficiente. Nada mudou na sua simulação.',
  insufficient_quantity: 'Na hora de executar, você não tinha essa quantidade na simulação. Nada mudou.',
  split: 'O ativo desdobrou ou agrupou, e o limite deixou de fazer sentido. Crie outra ordem com o preço novo.',
} as const

/** O que aconteceu, ou vai acontecer, com uma ordem simulada. */
export function simulationStory(order: Order, now = new Date()): string {
  if (order.cancel_requested) {
    return 'Você pediu para cancelar. Se ela ainda não tiver executado, será cancelada quando os próximos preços chegarem.'
  }
  switch (order.state) {
    case 'pending':
    case 'confirmed': {
      if (order.order_type === 'limit') {
        return `Só executa se o preço chegar a ${orderPrice(order, order.limit_price)} ou ${order.side === 'buy' ? 'menos' : 'mais'}, até ${formatDay(order.valid_until, now)}. O resultado aparece aqui.`
      }
      if (!order.executes_at) return 'O resultado aparece aqui quando os preços chegarem.'
      if (Date.parse(order.executes_at) <= now.getTime()) {
        return `Usa o preço de ${formatDay(order.executes_at, now)}, às ${hourOf(order.executes_at)}. O resultado aparece aqui quando os preços chegarem.`
      }
      // Na B3, os preços do pregão chegam na manhã seguinte.
      const result = order.market === 'b3' && dayWord(order.executes_at, now) === 'hoje' ? 'amanhã cedo, quando os preços chegam' : 'depois, quando os preços chegarem'
      return `Executa ${whenExecutes(order.market, order.executes_at, now)}. O resultado aparece aqui ${result}.`
    }
    case 'filled':
    case 'partially_filled':
      return `Executada em ${formatDay(order.executed_on ?? order.confirmed_at, now)}, a ${orderPrice(order, order.executed_price)} por unidade.`
    case 'rejected':
      return order.reject_reason ? REJECTED_LONG[order.reject_reason] : 'A ordem não pôde ser executada. Nada mudou na sua simulação.'
    case 'expired':
      return order.order_type === 'limit'
        ? `Venceu em ${formatDay(order.valid_until, now)} sem o preço chegar ao seu limite. Nada mudou na sua simulação.`
        : `Venceu em ${formatDay(order.valid_until, now)} sem negociação deste ativo. Nada mudou na sua simulação.`
    case 'cancelled':
      return 'Ordem cancelada. Nada mudou na sua simulação.'
    default:
      return 'Estamos conferindo esta ordem.'
  }
}

/** Título da tela de uma ordem. A simulada sempre diz que é simulação. */
export function orderPageTitle(order: Pick<Order, 'executor' | 'state'>): string {
  const simulated = order.executor === 'simulated'
  switch (order.state) {
    case 'handed_off': return 'Ordem pronta'
    case 'filled': return simulated ? 'Simulação executada' : 'Ordem executada'
    case 'partially_filled': return 'Ordem executada em parte'
    case 'cancelled': return simulated ? 'Simulação cancelada' : 'Ordem cancelada'
    case 'rejected': return simulated ? 'Simulação recusada' : 'Ordem recusada'
    case 'expired': return simulated ? 'Simulação vencida' : 'Ordem vencida'
    default: return simulated ? 'Simulação confirmada' : 'Ordem confirmada'
  }
}

// ---------- Lista ----------

export const ORDER_TABS = ['corretora', 'simulacao'] as const
export type OrderTab = (typeof ORDER_TABS)[number]
export const isOrderTab = (value: unknown): value is OrderTab => ORDER_TABS.includes(value as OrderTab)

/** Real e simulado nunca aparecem na mesma lista. */
export const ofExecutor = (orders: readonly Order[], executor: Executor) => orders.filter(order => order.executor === executor)

/** Sem aba na URL: a que tem pendência, senão a última usada, senão a que tem ordens. */
export function defaultTab(orders: readonly Order[], last: unknown): OrderTab {
  const prepared = ofExecutor(orders, 'prepared')
  if (prepared.some(order => order.needs_answer)) return 'corretora'
  if (isOrderTab(last)) return last
  return orders.length && !prepared.length ? 'simulacao' : 'corretora'
}

/** O que copiar: número puro, como a corretora aceita no campo. */
export const plainNumber = (value: number, decimals = 0) => value.toFixed(decimals).replace('.', ',')
