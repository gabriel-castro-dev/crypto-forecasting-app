import { describe, expect, it } from 'vitest'
import type { Position, Summary } from '~/types/portfolio'
import { applyPrices, awaitingPricesText, fromBinance, fromQuotes, latestTrade, priceNote, pricesNote, type LivePrice } from '~/utils/live-prices'

const NOW = new Date('2026-12-30T15:00:00Z')
const at = '2026-12-30T14:45:00Z'
const live = (price: number, previousClose: number | null, day = '2026-12-30', time = at): LivePrice => ({ price, previousClose, changePct: previousClose && (price / previousClose - 1) * 100, day, at: time })

const position = (symbol: string, quantity: number, price: number | null, invested: number | null): Position => ({
  market: 'b3', symbol, name: symbol, asset_class: 'stock', quantity, invested, price, price_date: price === null ? null : '2026-12-29', value: price === null ? null : quantity * price,
  average_price: invested && invested / quantity, weight_pct: 50, day_change_pct: 1, day_contribution: 5, result: null, result_pct: null, has_missing_history: false,
})
const summary = (...positions: Position[]) => ({
  total: positions.reduce((sum, p) => sum + (p.value ?? 0), 0), invested: 0, day_change: 10, day_change_pct: 1, session_date: '2026-12-29', last_transaction_date: '2026-12-10',
  unpriced_count: positions.filter(p => p.value === null).length, positions, year: { start_date: '2026-01-01', return_pct: 5, cdi_pct: 13, ibov_pct: 3 }, awaiting_prices: [], has_sales: false,
  open_issues: { unrecognized: [], differences: [], missing_splits: [] },
}) as Summary

describe('carteira com preços do momento', () => {
  it('refaz valor, resultado, peso e variação do dia', () => {
    const result = applyPrices(summary(position('A', 100, 40, 3000), position('B', 10, 100, 1000)), { A: live(42, 40), B: live(99, 100) })
    expect(result).toMatchObject({ total: 5190, day_change: 190, day_change_pct: 3.8, session_date: '2026-12-30' })
    expect(result.positions[0]).toMatchObject({ price: 42, value: 4200, result: 1200, result_pct: 40, day_contribution: 200, price_at: at })
    expect(result.positions[1]!.weight_pct).toBeCloseTo(19.075, 2)
    expect(result.year?.return_pct).toBe(5)
    expect(latestTrade(result)).toBe(at)
  })

  it('não troca o fechamento por um negócio do mesmo pregão', () => {
    const before = summary(position('A', 100, 40, 3000))
    expect(applyPrices(before, { A: live(39.9, 38, '2026-12-29', '2026-12-29T21:05:00Z') })).toBe(before)
    expect(applyPrices(before, {})).toBe(before)
    expect(latestTrade(before)).toBeNull()
  })

  it('ativo que ainda não negociou hoje fica parado, e não atrapalha a conta', () => {
    const result = applyPrices(summary(position('A', 100, 40, 3000), position('B', 10, 100, 1000)), { A: live(42, 40), B: live(100, null, '2026-12-29') })
    expect(result).toMatchObject({ total: 5200, day_change: 200 })
    expect(result.positions[1]).toMatchObject({ price: 100, day_change_pct: 0 })
  })

  it('sem todas as cotações, ou com compra no dia, não inventa a variação', () => {
    const base = summary(position('A', 100, 40, 3000), position('B', 10, 100, 1000))
    expect(applyPrices(base, { A: live(42, 40) })).toMatchObject({ total: 5200, day_change: null, day_change_pct: null })
    expect(applyPrices({ ...base, last_transaction_date: '2026-12-30' }, { A: live(42, 40), B: live(99, 100) }).day_change).toBeNull()
  })

  it('dá valor a quem não tinha preço', () => {
    const result = applyPrices(summary(position('A', 100, null, 3000)), { A: live(42, 40) })
    expect(result).toMatchObject({ total: 4200, unpriced_count: 0 })
  })
})

it('só usa cotação do momento, nunca o fechamento de reserva', () => {
  const quote = { symbol: 'A', kind: 'delayed' as const, price: 42, previous_close: 40, change_pct: 5, trade_date: '2026-12-30', traded_at: at, source: 'yahoo' }
  expect(fromQuotes({ quotes: [quote, { ...quote, symbol: 'B', kind: 'close', traded_at: null }] })).toEqual({ A: { price: 42, previousClose: 40, changePct: 5, day: '2026-12-30', at } })
})

it('lê a mensagem da Binance e ignora o que não reconhece', () => {
  const price = fromBinance('{"e":"24hrMiniTicker","E":1798636099016,"s":"BTCUSDT","c":"110.00","o":"100.00"}')
  expect(price).toMatchObject({ price: 110, day: '2026-12-30' })
  expect(price?.changePct).toBeCloseTo(10)
  for (const text of ['', 'null', '{}', '{"c":"x","o":"1","E":1}']) expect(fromBinance(text)).toBeNull()
})

it('diz de quando é o preço e quanto a fonte atrasa', () => {
  const open = { at, delayMinutes: 15, marketOpen: true }
  expect(priceNote(open, NOW)).toBe('Último negócio às 11:45, com atraso de cerca de 15 min.')
  expect(pricesNote(open, NOW)).toBe('Preços de hoje, até 11:45, com atraso de cerca de 15 min.')
  const closed = { at: '2026-12-29T21:05:00Z', delayMinutes: 15, marketOpen: false }
  expect(priceNote(closed, NOW)).toBe('Último negócio de ontem, 29/12 às 18:05.')
  expect(awaitingPricesText(['A', 'B', 'C', 'D'])).toContain('A, B, C e mais 1,')
})
