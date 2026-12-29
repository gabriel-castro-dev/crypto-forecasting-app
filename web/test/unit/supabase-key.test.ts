import { describe, expect, it } from 'vitest'
import { publicSupabaseKey } from '../../config/supabase-key'

const jwt = (role: string) =>
  `header.${Buffer.from(JSON.stringify({ role })).toString('base64url')}.signature`

describe('publicSupabaseKey', () => {
  it('nunca usa a chave secreta do servidor, mesmo sem chave pública', () => {
    expect(publicSupabaseKey({ SUPABASE_KEY: 'sb_secret_x' })).toBe('')
  })

  it('aceita a chave pública do servidor ou a específica do front', () => {
    expect(publicSupabaseKey({ SUPABASE_PUBLISHABLE_KEY: 'sb_publishable_a' })).toBe('sb_publishable_a')
    expect(publicSupabaseKey({
      SUPABASE_PUBLISHABLE_KEY: 'sb_publishable_a',
      NUXT_PUBLIC_SUPABASE_KEY: jwt('anon'),
    })).toBe(jwt('anon'))
  })

  it.each(['sb_secret_x', jwt('service_role')])('recusa chave secreta na variável pública', (key) => {
    expect(() => publicSupabaseKey({ NUXT_PUBLIC_SUPABASE_KEY: key })).toThrow(/publishable/)
  })
})
