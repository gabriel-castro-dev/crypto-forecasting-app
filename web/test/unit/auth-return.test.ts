import { describe, expect, it } from 'vitest'
import { confirmFailure, safeReturnPath } from '../../app/utils/auth-return'

describe('safeReturnPath', () => {
  it.each(['/carteira?aba=risco', '/ativo/b3/PETR4', '/confirmacoes'])('volta para %s', path => expect(safeReturnPath(path)).toBe(path))
  it.each([null, undefined, '', '//outro.com', '/\\outro.com', 'https://outro.com', '/login?reason=expired', '/confirm'])('ignora %s', path => expect(safeReturnPath(path)).toBe('/'))
})

describe('confirmFailure', () => {
  it('link de e-mail vencido', () => expect(confirmFailure({ type: null, error: 'access_denied', errorCode: 'otp_expired' })).toBe('confirm-failed'))
  it('Google cancelado', () => expect(confirmFailure({ type: null, error: 'access_denied', errorCode: null })).toBe('google-failed'))
})
