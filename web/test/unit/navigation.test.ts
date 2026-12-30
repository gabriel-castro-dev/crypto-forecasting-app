import { describe, expect, it } from 'vitest'
import { legacyTarget } from '../../app/utils/legacy-routes'
import { backTarget, isNavActive, MAIN_NAV, sidebarNav } from '../../app/utils/nav'

describe('endereços antigos', () => {
  it('gráficos e previsões abrem o ativo e preservam tf', () => {
    expect(legacyTarget('/graficos', { symbol: 'btcusdt', tf: '1d' })).toEqual({ path: '/ativo/crypto/BTCUSDT', query: { tf: '1d' } })
    expect(legacyTarget('/previsoes', { symbol: 'ETHUSDT' })).toEqual({ path: '/ativo/crypto/ETHUSDT', query: {} })
    expect(legacyTarget('/graficos', {})).toEqual({ path: '/descobrir', query: {} })
  })
  it('mercado e preferências', () => {
    expect(legacyTarget('/mercado', { symbol: 'BTCUSDT', tf: '1h' })).toEqual({ path: '/descobrir', query: { symbol: 'BTCUSDT', tf: '1h', mercado: 'crypto' } })
    expect(legacyTarget('/preferencias', {})).toEqual({ path: '/perfil' })
  })
})

describe('menu', () => {
  const active = (path: string) => MAIN_NAV.filter(item => isNavActive(item, path)).map(item => item.label)
  it('marca o item da tela aberta', () => {
    expect(active('/')).toEqual(['Início'])
    expect(active('/ativo/b3/PETR4')).toEqual(['Descobrir'])
    expect(active('/ordens/nova')).toEqual(['Ordens'])
    expect(active('/carteira/importar')).toEqual(['Carteira'])
    expect(active('/perfil')).toEqual([])
  })
  it('Mudanças só entra na barra lateral com aviso publicado', () => {
    expect(sidebarNav(0)).toEqual(MAIN_NAV)
    expect(sidebarNav(1).at(-1)?.to).toBe('/mudancas')
  })
  it('voltar leva à origem; sem ela, ao padrão', () => {
    expect(backTarget('/', '/descobrir')).toEqual({ label: 'Início', to: '/' })
    expect(backTarget('/descobrir?mercado=crypto', '/descobrir')).toEqual({ label: 'Descobrir', to: '/descobrir?mercado=crypto' })
    expect(backTarget('/ativo/b3/VALE3', '/descobrir')).toEqual({ label: 'Descobrir', to: '/descobrir' })
    expect(backTarget(null, '/descobrir').to).toBe('/descobrir')
  })
})
