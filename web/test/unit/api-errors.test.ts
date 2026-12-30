import { describe, expect, it } from 'vitest'
import { ApiError, describeError, isApiError, messageOf, networkError, normalizeApiError, unwrapApiError } from '../../app/utils/api-errors'
import { possibleDuplicate } from '../../app/utils/executed-form'

describe('normalizeApiError', () => {
  it('401 → unauthorized with generic message (string detail)', () => {
    const err = normalizeApiError(401, { detail: 'Invalid or expired token' }, 'GET /klines/1h')
    expect(err.kind).toBe('unauthorized')
    expect(err.status).toBe(401)
    expect(err.message).toMatch(/sessão terminou/)
  })
  it('422 → validation with detail array preserved', () => {
    const detail = [{ loc: ['path', 'timeframe'], msg: 'Input should be 15m, 1h or 1d', type: 'enum' }]
    const err = normalizeApiError(422, { detail }, 'GET /klines/2h')
    expect(err.kind).toBe('validation')
    expect(err.details).toEqual(detail)
  })
  it('5xx → server even when body is plain text', () => {
    const err = normalizeApiError(503, 'Internal Server Error', 'GET /klines/1h')
    expect(err.kind).toBe('server')
    expect(describeError(err)).toBe('GET /klines/1h · 503')
  })
  it('503 com detail → unavailable: a parte ainda não existe', () => {
    const err = normalizeApiError(503, { detail: 'Proventos ainda não disponíveis.' })
    expect(err.kind).toBe('unavailable')
    expect(err.message).toBe('Proventos ainda não disponíveis.')
  })
  it('other 4xx keeps the API detail when it is a string', () => {
    const err = normalizeApiError(404, { detail: 'Not Found' })
    expect(err.kind).toBe('client')
    expect(err.message).toBe('Not Found')
    expect(describeError(err)).toBe('HTTP 404')
  })
  it('recusa com code chega inteira à tela', () => {
    const body = { detail: 'Você já importou.', code: 'possible_duplicate', trade_date: '2026-12-29' }
    expect(normalizeApiError(409, body)).toMatchObject({ kind: 'client', message: 'Você já importou.', details: body })
    expect(possibleDuplicate(normalizeApiError(409, body))).toBe('2026-12-29')
    expect(possibleDuplicate(normalizeApiError(409, { detail: 'Outra recusa.' }))).toBeNull()
    expect(possibleDuplicate(networkError())).toBeNull()
  })
})

describe('networkError / isApiError', () => {
  it('has null status and a network kind', () => {
    const err = networkError('GET /symbols', new TypeError('fetch failed'))
    expect(err.kind).toBe('network')
    expect(err.status).toBeNull()
    expect(describeError(err)).toBe('GET /symbols · rede')
    expect(isApiError(err)).toBe(true)
    expect(isApiError(new Error('x'))).toBe(false)
    expect(err).toBeInstanceOf(ApiError)
  })
})

describe('unwrapApiError / messageOf', () => {
  it('finds the ApiError inside a wrapper (Nuxt createError keeps it in cause)', () => {
    const inner = normalizeApiError(503, 'Service Unavailable', 'GET /klines/1h')
    const wrapped = Object.assign(new Error(inner.message), { cause: inner, statusCode: 500 })
    expect(unwrapApiError(wrapped)).toBe(inner)
    expect(describeError(wrapped)).toBe('GET /klines/1h · 503')
    expect(messageOf(wrapped)).toMatch(/servidor não respondeu/)
    expect(messageOf(new Error('x'), 'fallback')).toBe('fallback')
  })
})
