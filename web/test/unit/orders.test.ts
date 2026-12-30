import { describe, expect, it } from 'vitest'
import type { Order } from '../../app/types/orders'
import { executedFrom, executedSchema, toExecuted } from '../../app/utils/executed-form'
import { assetFromQuery, formFromQuery, readOrderForm, startingSize, type OrderForm } from '../../app/utils/order-form'
import { defaultTab, ofExecutor, orderDay, orderLine, orderPageTitle, orderSummaryLine, plainNumber, simulationStory, STATE_LOOK, whenExecutes } from '../../app/utils/orders'
import { ORDERS } from '../e2e/orders-data'

const NOW = new Date('2026-12-30T08:30:00-03:00')
const plain = (text: string) => text.replaceAll('\u00a0', ' ')
const [ready, , expired, pending, filled, rejected] = ORDERS as [Order, Order, Order, Order, Order, Order]

describe('quando executa', () => {
  it('B3 fala em abertura; cripto, na hora em que o dia vira', () => {
    expect(whenExecutes('b3', '2026-12-30T13:00:00Z', NOW)).toBe('na abertura de hoje, 30/12, às 10h')
    expect(whenExecutes('b3', '2027-01-04T13:00:00Z', NOW)).toBe('na abertura de 04/01/2027, às 10h')
    expect(whenExecutes('crypto', '2026-12-31T00:00:00Z', NOW)).toBe('hoje, 30/12, às 21h')
    expect(whenExecutes('crypto', '2027-01-02T00:00:00Z', NOW)).toBe('em 01/01/2027, às 21h')
  })
})

describe('textos da ordem', () => {
  it('linha da lista conforme o estado', () => {
    expect(orderLine(pending, NOW)).toBe('Executa na abertura de hoje, 30/12, às 10h')
    expect(orderLine(pending, new Date('2026-12-30T15:00:00-03:00'))).toBe('Esperando os preços de 30/12')
    expect(plain(orderLine(filled, NOW))).toBe('A R$ 56,90 cada')
    expect(orderLine(rejected, NOW)).toBe('Faltou saldo')
    expect(plain(orderLine(expired, NOW))).toBe('Até R$ 22,00 cada')
    expect(plain(orderLine({ ...expired, side: 'sell' }, NOW))).toBe('A partir de R$ 22,00 cada')
    expect(plain(orderLine({ ...filled, state: 'partially_filled', quantity: 50, executed_quantity: 30 }, NOW))).toBe('30 de 50, a R$ 56,90 cada')
    expect(orderLine({ ...pending, cancel_requested: true }, NOW)).toContain('Cancelamento pedido')
  })
  it('o dia do quadradinho: execução, vencimento ou confirmação', () => {
    expect([filled, expired, rejected].map(orderDay)).toEqual(['2026-12-02', '2026-11-06', '2026-12-28'])
    expect(plain(orderSummaryLine(expired, NOW))).toBe('Venceu em 06/11. Até R$ 22,00 cada.')
    expect(plain(orderSummaryLine(filled, NOW))).toBe('02/12. A R$ 56,90 cada.')
  })
  it('o título da simulada sempre diz simulação, menos no parcial, que ela não usa', () => {
    for (const state of Object.keys(STATE_LOOK) as Order['state'][]) {
      if (state === 'partially_filled') continue
      if (state === 'handed_off') continue
      expect(orderPageTitle({ executor: 'simulated', state })).toMatch(/^Simulação/)
      expect(orderPageTitle({ executor: 'prepared', state })).toMatch(/^Ordem/)
    }
  })
  it('a história da simulada não promete preço nem data errada', () => {
    expect(simulationStory(pending, NOW)).toContain('amanhã cedo')
    expect(simulationStory({ ...pending, executes_at: '2027-01-04T13:00:00Z' }, NOW)).toContain('quando os preços chegarem')
    expect(simulationStory(rejected, NOW)).toContain('Nada mudou na sua simulação')
    expect(simulationStory({ ...rejected, reject_reason: 'split' }, NOW)).toContain('desdobrou')
  })
})

describe('abas', () => {
  it('real e simulado nunca na mesma lista', () => {
    expect(ofExecutor(ORDERS, 'prepared').some(row => row.executor === 'simulated')).toBe(false)
    expect(ofExecutor(ORDERS, 'prepared').length + ofExecutor(ORDERS, 'simulated').length).toBe(ORDERS.length)
  })
  it('abre onde há pendência, senão na última usada', () => {
    expect(defaultTab(ORDERS, 'simulacao')).toBe('corretora')
    const settled = ORDERS.filter(row => !row.needs_answer)
    expect(defaultTab(settled, 'simulacao')).toBe('simulacao')
    expect(defaultTab(settled, 'qualquer')).toBe('corretora')
    expect(defaultTab(ofExecutor(ORDERS, 'simulated'), '')).toBe('simulacao')
    expect(defaultTab([], '')).toBe('corretora')
  })
})

describe('formulário de nova ordem', () => {
  const itub = { market: 'b3', symbol: 'ITUB4', name: 'Itaú', asset_class: 'stock' } as const
  const btc = { market: 'crypto', symbol: 'BTCUSDT', name: 'Bitcoin', asset_class: 'crypto' } as const
  const form = (fields: Partial<OrderForm>): OrderForm => ({ ...formFromQuery({}, NOW), asset: itub, quantity: '100', ...fields })

  it('começo pela URL; cripto nunca abre em preparar', () => {
    expect(formFromQuery({ modo: 'preparar', side: 'sell' }, NOW)).toMatchObject({ executor: 'prepared', side: 'sell' })
    expect(formFromQuery({ modo: 'preparar', market: 'crypto' }, NOW).executor).toBe('simulated')
    expect(assetFromQuery({ symbol: 'itub4' })).toEqual({ market: 'b3', symbol: 'ITUB4' })
    expect(assetFromQuery({ symbol: '../x' })).toBeNull()
  })
  it('a validade sugerida nunca cai em fim de semana', () => {
    const suggested = (day: string) => formFromQuery({}, new Date(`${day}T08:30:00-03:00`)).validUntil
    expect(suggested('2026-12-29')).toBe('2027-01-08')
    expect(suggested('2026-12-30')).toBe('2027-01-08')
    expect(suggested('2026-12-31')).toBe('2027-01-08')
    expect(suggested('2027-01-01')).toBe('2027-01-11')
  })
  it('tamanho inicial: um lote', () => {
    expect(startingSize('stock', 'buy').quantity).toBe('100')
    expect(startingSize('fii', 'buy').quantity).toBe('1')
    expect(startingSize('crypto', 'buy').sizeBy).toBe('amount')
  })
  it('monta o pedido com quantidade ou valor, nunca os dois', () => {
    expect(readOrderForm(form({}), NOW).body).toEqual({ executor: 'simulated', market: 'b3', symbol: 'ITUB4', side: 'buy', order_type: 'market', quantity: 100 })
    const byAmount = readOrderForm(form({ sizeBy: 'amount', amount: '1.000,00' }), NOW).body
    expect(byAmount).toMatchObject({ amount: 1000 })
    expect(byAmount).not.toHaveProperty('quantity')
    expect(readOrderForm(form({ priceType: 'limit', limit: '38,00' }), NOW).body).toMatchObject({ order_type: 'limit', limit_price: 38, valid_until: '2027-01-08' })
    expect(readOrderForm(form({ asset: btc, executor: 'prepared', quantity: '0,25' }), NOW).body).toMatchObject({ executor: 'simulated', quantity: 0.25 })
  })
  it('vazio pede; errado marca o campo', () => {
    expect(readOrderForm(form({ quantity: '' }), NOW)).toMatchObject({ body: null, errors: {}, missing: 'Informe a quantidade para ver o resumo.' })
    expect(readOrderForm(form({ quantity: '10,5' }), NOW).errors.quantity).toBe('Informe uma quantidade inteira.')
    expect(readOrderForm(form({ quantity: 'abc' }), NOW).errors.quantity).toBeTruthy()
    expect(readOrderForm(form({ priceType: 'limit', limit: '38', validUntil: '2026-12-01' }), NOW).errors.validUntil).toBe('Esta data já passou.')
    expect(readOrderForm(form({ asset: null }), NOW).body).toBeNull()
  })
})

describe('já executei', () => {
  it('abre com o limite; a preço do momento, sem preço', () => {
    expect(executedFrom(ready, NOW)).toEqual({ quantity: '150', price: '46,50', date: '2026-12-30', costs: '' })
    expect(executedFrom({ ...ready, limit_price: null }, NOW).price).toBe('')
  })
  it('confere data e números; taxas vazias ficam com o servidor', () => {
    const schema = executedSchema(ready, NOW)
    const state = executedFrom(ready, NOW)
    expect(schema.safeParse(state).success).toBe(true)
    expect(schema.safeParse({ ...state, date: '2026-12-27' }).success).toBe(false)
    expect(schema.safeParse({ ...state, date: '2026-12-31' }).success).toBe(false)
    expect(schema.safeParse({ ...state, quantity: '1,5' }).success).toBe(false)
    expect(toExecuted(state)).toEqual({ quantity: 150, price: 46.5, date: '2026-12-30' })
    expect(toExecuted({ ...state, costs: '4,90' }).costs).toBe(4.9)
  })
})

it('copia número puro, com vírgula', () => {
  expect(plainNumber(1500)).toBe('1500')
  expect(plainNumber(38, 2)).toBe('38,00')
})
