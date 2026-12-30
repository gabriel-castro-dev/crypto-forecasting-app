import { describe, expect, it } from 'vitest'
import type { DailyBar } from '~/types/api'
import { alignIndicator, candleStep, chartTitle, periodStart, priceNumber, rangeOutline, toCandles } from '~/utils/price-chart'

const bar = (trade_date: string, open: number, high: number, low: number, close: number): DailyBar => ({ trade_date, open, high, low, close, adj_close: close, volume: 1, source: 'teste' })

describe('gráfico de preço', () => {
  it('início do período não estoura o mês', () => {
    expect(periodStart('1a', new Date('2026-12-30T12:00:00Z'))).toBe('2025-12-30')
    expect(periodStart('1m', new Date('2026-03-31T12:00:00Z'))).toBe('2026-02-28')
    expect(chartTitle('1a', 'USD')).toBe('Preço em dólar em 12 meses')
  })

  it('junta as barras em semanas de segunda a domingo, da mais antiga para a mais nova', () => {
    // 28/12/2026 é segunda.
    const bars = [bar('2026-12-29', 12, 15, 11, 14), bar('2026-12-28', 10, 13, 9, 12), bar('2026-12-23', 8, 9, 7, 8.5)]
    expect(toCandles(bars, 'week')).toEqual([
      { date: '2026-12-23', open: 8, high: 9, low: 7, close: 8.5 },
      { date: '2026-12-29', open: 10, high: 15, low: 9, close: 14 },
    ])
    expect(toCandles(bars, 'day')).toHaveLength(3)
    expect(toCandles(bars, 'month')).toHaveLength(1)
    expect(candleStep('1a', false)).toBe('day')
    expect(candleStep('1a', true)).toBe('week')
  })

  it('indicador vem da última sessão da vela; sem histórico, fica vazio', () => {
    const candles = toCandles([bar('2026-12-29', 1, 1, 1, 1), bar('2026-12-23', 1, 1, 1, 1)], 'day')
    expect(alignIndicator(candles, [{ trade_date: '2026-12-29', sma_20: 37.6 }], 'sma_20')).toEqual([null, 37.6])
  })

  it('a faixa sai do último preço e termina nos limites', () => {
    const outline = rangeOutline(38, 36, 42, 4)
    expect(outline[0]).toEqual({ lower: 38, upper: 38 })
    expect(outline.at(-1)).toEqual({ lower: 36, upper: 42 })
    expect(outline[1]).toEqual({ lower: 37, upper: 40 })
  })

  it('preço pequeno não vira zero', () => {
    expect(priceNumber(0.00001234)).toBe('0,00001234')
    expect(priceNumber(98123.4, { short: true })).toBe('98.123')
    expect(priceNumber(null)).toBe('Sem dado')
  })
})
