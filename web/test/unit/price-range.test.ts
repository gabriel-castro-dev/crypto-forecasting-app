import { describe, expect, it } from 'vitest'
import type { AssetForecast, ForecastPoint, Scorecard, Signal } from '~/types/api'
import { hitChance, hitRateText, pickRange, rangeEnd, rangeHelp, rangeSentence, rangesFromAssetForecast, rangesFromCryptoForecasts, rangeTitle, termLabel } from '~/utils/price-range'
import { signalView } from '~/utils/signals'

const text = (value: string) => value.replaceAll('\u00a0', ' ')

const forecast = (horizon_sessions: number, is_fallback = false): AssetForecast => ({
  horizon_sessions, is_fallback, reference_price: 38.42, reference_date: '2026-12-29', target_date: '2027-01-29',
  lower: 35.9, median: 38.6, upper: 41.2, volatility: 20.6, usual_volatility: 21, volatility_level: 'low', volatility_is_fallback: true, model_version: 'teste',
})

const point = (horizon_days: number): ForecastPoint => ({
  symbol: 'ETHUSDT', model_version: 'v', run_at: '2026-12-30T00:15:00Z', target_time: new Date(Date.UTC(2026, 11, 29 + horizon_days)).toISOString(),
  horizon_days, predicted_close: 2964, predicted_log_return: 0, pred_lower: 2700, pred_upper: 3200, is_fallback: true,
})

describe('faixa', () => {
  it('abre no prazo padrão de cada mercado e aceita a escolha', () => {
    const b3 = rangesFromAssetForecast([forecast(63), forecast(5), forecast(21)])
    expect(b3.map(range => range.sessions)).toEqual([5, 21, 63])
    expect(pickRange(b3, null, 'b3')?.sessions).toBe(21)
    expect(pickRange(b3, 63, 'b3')?.sessions).toBe(63)
    expect(rangeEnd(b3[0]!)).toBe('até 29/01')
    expect(pickRange([], null, 'b3')).toBeNull()

    const crypto = rangesFromCryptoForecasts([1, 2, 3, 4, 5, 6, 7].map(point))
    expect(crypto.map(range => termLabel(range.sessions, 'crypto'))).toEqual(['1 dia', '3 dias', '7 dias'])
    expect(pickRange(crypto, null, 'crypto')).toMatchObject({ sessions: 7, referenceDate: '2026-12-29', targetDate: '2027-01-05', volatility: null })
  })

  it('faixa histórica não fala como previsão', () => {
    const [model] = rangesFromAssetForecast([forecast(21)])
    const [historical] = rangesFromAssetForecast([forecast(21, true)])
    expect(rangeTitle(model!)).toBe('Faixa provável')
    expect(text(rangeSentence(model!, 'b3', 'BRL'))).toBe('Daqui a 1 mês, o preço deve estar entre R$ 35,90 e R$ 41,20')
    expect(rangeTitle(historical!)).toBe('Faixa histórica')
    expect(text(rangeSentence(historical!, 'b3', 'BRL'))).toBe('Pelo histórico, daqui a 1 mês o preço costuma terminar entre R$ 35,90 e R$ 41,20')
  })

  it('acerto só do mesmo prazo, e só quando já dá para concluir', () => {
    const row = { hits: 1270, total: 1650, historical: 0, sessions: 40, is_conclusive: true }
    const scorecard: Scorecard = {
      ...row, market: 'b3', expected_rate: 0.8, latest: [],
      horizons: [{ ...row, horizon_sessions: 21 }, { ...row, horizon_sessions: 63, sessions: 3, is_conclusive: false }],
    }
    expect(hitRateText(scorecard, 21)).toEqual({ text: 'Nesse prazo, acertamos 77 de 100 vezes', conclusive: true })
    expect(hitRateText(scorecard, 63)?.conclusive).toBe(false)
    expect(hitRateText(scorecard, 5)?.conclusive).toBe(false)
    expect(hitRateText(null, 21)).toBeNull()
  })
})

describe('sinais', () => {
  const now = new Date('2026-12-30T15:00:00Z')
  const signal = (patch: Partial<Signal>): Signal => ({ kind: 'above_range', reason_values: {}, date: '2026-12-29', horizon_sessions: 5, is_fallback: true, ...patch })

  it('conta o fato, o motivo e a data', () => {
    const above = signalView(signal({ reason_values: { lower: 37, upper: 39.8, reference_price: 38, price: 40.15 } }), now)
    expect(above?.title).toBe('O preço passou da faixa histórica')
    expect(above?.tile).toBe('40,15')
    expect(text(above!.text)).toBe('O histórico apontava até R$ 39,80 em 1 semana; terminou em R$ 40,15 em 29/12, já somando os proventos.')

    const risk = signalView(signal({ kind: 'risk_up', horizon_sessions: 21, reason_values: { volatility: 57.2, usual_volatility: 46 } }), now)
    expect(risk?.tile).toBe('3,6%')
    expect(risk?.text).toBe('Oscila cerca de 3,6% por dia. O normal dele é 2,9%. Medido em 29/12.')
  })

  it('sem os números do motivo, não aparece', () => {
    expect(signalView(signal({}), now)).toBeNull()
  })
})

it('acerto da faixa: o medido em 3 meses de ações, o alvo nos outros prazos e em cripto', () => {
  expect(hitChance(63, 'b3')).toMatchObject({ inside: 3, total: 4, isMeasured: true })
  for (const [sessions, market] of [[5, 'b3'], [21, 'b3'], [7, 'crypto']] as const) expect(hitChance(sessions, market)).toMatchObject({ inside: 8, total: 10, isMeasured: false })
  expect(rangeHelp({ sessions: 63, isHistorical: true }, 'b3')).toBe('Onde o preço deve estar no fim do prazo. Nos testes com o passado, terminou dentro dela em cerca de 3 de cada 4 vezes. Conta também os proventos do período.')
  expect(rangeHelp({ sessions: 5, isHistorical: false }, 'b3')).toContain('em 8 de cada 10 casos, segundo nosso modelo')
})
