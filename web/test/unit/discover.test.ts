import { describe, expect, it } from 'vitest'
import { assetLabel, assetUnit } from '~/utils/asset-label'
import { compactVolume, parseRemembered, readDiscoverQuery, resolveMarket, writeDiscoverQuery } from '~/utils/discover'

describe('Descobrir', () => {
  it('endereço guarda só o que saiu do padrão e volta igual', () => {
    const state = readDiscoverQuery({ mercado: 'b3', tipo: 'fiis', lista: 'altas', q: 'log' })
    expect(state).toEqual({ market: 'b3', assetClass: 'fii', list: 'gainers', q: 'log' })
    expect(writeDiscoverQuery(state)).toEqual({ mercado: 'b3', tipo: 'fiis', lista: 'altas', q: 'log' })
    expect(readDiscoverQuery({ mercado: 'lua', tipo: 'x', lista: ['altas'] })).toEqual({ market: null, assetClass: 'todos', list: 'most_traded', q: '' })
    expect(writeDiscoverQuery({ ...state, market: 'crypto', list: 'most_traded', q: '' })).toEqual({ mercado: 'crypto' })
  })

  it('mercado: endereço, última escolha e padrão do Perfil, nesta ordem', () => {
    const remembered = { market: 'crypto', preferred: 'b3' } as const
    expect(resolveMarket({ fromUrl: 'b3', remembered, preferred: 'b3' })).toBe('b3')
    expect(resolveMarket({ fromUrl: null, remembered, preferred: null })).toBe('crypto')
    expect(resolveMarket({ fromUrl: null, remembered, preferred: 'b3' })).toBe('crypto')
    expect(resolveMarket({ fromUrl: null, remembered: null, preferred: 'crypto' })).toBe('crypto')
    expect(resolveMarket({ fromUrl: null, remembered: null, preferred: null })).toBeNull()
    // O padrão mudou no Perfil depois da última escolha: ele volta a valer.
    expect(resolveMarket({ fromUrl: null, remembered: { market: 'b3', preferred: 'b3' }, preferred: 'crypto' })).toBe('crypto')
  })

  it('volume com três algarismos', () => {
    expect([1.42e9, 864e6, 18.6e6, 9.05e6, 12_345].map(compactVolume)).toEqual(['1,42 bi', '864 mi', '18,6 mi', '9,05 mi', '12.345'])
  })

  it('escolha guardada estragada é ignorada', () => {
    expect(parseRemembered('{')).toBeNull()
    expect(parseRemembered('{"market":"b3"}')).toBeNull()
    expect(parseRemembered('{"market":"b3","preferred":"crypto"}')).toEqual({ market: 'b3', preferred: 'crypto' })
  })

  it('cripto aparece pelo nome, não pelo par', () => {
    expect(assetLabel({ market: 'crypto', symbol: 'ETHUSDT', name: 'ETHUSDT' })).toEqual({ code: 'ETH', name: 'Ethereum' })
    expect(assetLabel({ market: 'crypto', symbol: 'NOVAUSDT', name: 'NOVAUSDT' })).toEqual({ code: 'NOVA', name: '' })
    expect(assetLabel({ market: 'b3', symbol: 'ITUB4', name: 'Itaú' })).toEqual({ code: 'ITUB4', name: 'Itaú' })
    expect([assetUnit('stock'), assetUnit('stock', 200), assetUnit('fii')]).toEqual(['ação', 'ações', 'cota'])
  })
})
