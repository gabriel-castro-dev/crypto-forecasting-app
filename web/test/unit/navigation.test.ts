import { describe, expect, it } from 'vitest'
import { legacyTarget } from '../../app/utils/legacy-routes'
import { assetBackTarget, assetOrigin, backTarget, isNavActive, MAIN_NAV } from '../../app/utils/nav'

describe('endereços antigos', () => {
  it('gráficos e previsões abrem o ativo e preservam tf', () => {
    expect(legacyTarget('/graficos', { symbol: 'btcusdt', tf: '1d' })).toEqual({ path: '/ativo/crypto/BTCUSDT', query: { tf: '1d' } })
    expect(legacyTarget('/previsoes', { symbol: 'ETHUSDT' })).toEqual({ path: '/ativo/crypto/ETHUSDT', query: {} })
    expect(legacyTarget('/graficos', {})).toEqual({ path: '/descobrir', query: {} })
  })
  it('mercado e preferências', () => {
    expect(legacyTarget('/mercado', { symbol: 'BTCUSDT', tf: '1h' })).toEqual({ path: '/descobrir', query: { symbol: 'BTCUSDT', tf: '1h', mercado: 'crypto' } })
    expect(legacyTarget('/preferencias', {})).toEqual({ path: '/perfil' })
    expect(legacyTarget('/carteira/imposto', { mes: '2026-11' })).toEqual({ path: '/carteira', query: { mes: '2026-11', aba: 'imposto' } })
  })
  it('a lista de mudanças virou um assunto de Notícias', () => {
    expect(legacyTarget('/mudancas', {})).toEqual({ path: '/noticias', query: { assunto: 'regras' } })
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
  it('uma mudança de regra fica dentro de Notícias', () => {
    expect(active('/noticias')).toEqual(['Notícias'])
    expect(active('/mudancas/regra-futura')).toEqual(['Notícias'])
  })
  it('voltar leva à origem; sem ela, ao padrão', () => {
    expect(backTarget('/', '/descobrir')).toEqual({ label: 'Início', to: '/' })
    expect(backTarget('/descobrir?mercado=crypto', '/descobrir')).toEqual({ label: 'Descobrir', to: '/descobrir?mercado=crypto' })
    expect(backTarget('/ativo/b3/VALE3', '/descobrir')).toEqual({ label: 'Descobrir', to: '/descobrir' })
    expect(backTarget(null, '/descobrir').to).toBe('/descobrir')
  })
  it('voltar ao ativo usa o código que a tela mostra', () => {
    expect(assetBackTarget('/ativo/b3/ITUB4')).toEqual({ label: 'ITUB4', to: '/ativo/b3/ITUB4' })
    expect(assetBackTarget('/ativo/crypto/BTCUSDT')).toEqual({ label: 'BTC', to: '/ativo/crypto/BTCUSDT' })
    expect(assetBackTarget('/ordens', '/ordens').label).toBe('Ordens')
  })
  it('ida a Simular ou ao Placar não muda a origem do ativo', () => {
    expect(assetOrigin('/carteira?aba=proventos', null)).toBe('/carteira?aba=proventos')
    expect(assetOrigin('/ordens/nova?symbol=ITUB4', '/carteira')).toBe('/carteira')
    expect(assetOrigin('/placar', '/')).toBe('/')
    expect(assetOrigin('/placar', undefined)).toBeNull()
    expect(assetOrigin('/descobrir', '/carteira')).toBe('/descobrir')
    expect(assetOrigin(null, '/carteira')).toBeNull()
  })
})
