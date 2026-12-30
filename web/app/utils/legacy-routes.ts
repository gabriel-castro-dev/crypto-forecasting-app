import type { LocationQuery, RouteLocationRaw } from 'vue-router'
import { assetPath } from './assets'
import { newsTopicRoute } from './news-topics'

const LEGACY_PATHS = ['/graficos', '/previsoes', '/mercado', '/preferencias', '/mudancas', '/carteira/imposto'] as const

/** Endereços antigos → rotas novas, com `symbol` e `tf` preservados (Design.md, seção 3). */
export function legacyTarget(path: string, query: LocationQuery): RouteLocationRaw {
  const { symbol, ...rest } = query
  const code = typeof symbol === 'string' ? symbol.trim().toUpperCase() : ''

  // Vendas e imposto era página; virou aba, e o mês pedido continua.
  if (path === '/carteira/imposto') return { path: '/carteira', query: { ...query, aba: 'imposto' } }
  if (path === '/preferencias') return { path: '/perfil' }
  // A lista de mudanças de regra é um assunto de Notícias; cada mudança segue em `/mudancas/{id}`.
  if (path === '/mudancas') return newsTopicRoute('regras')
  if (path === '/mercado') return { path: '/descobrir', query: { ...query, mercado: 'crypto' } }
  if (code) return { path: assetPath('crypto', code), query: rest }
  return { path: '/descobrir', query: rest }
}

export const legacyRoutes = LEGACY_PATHS.map(path => ({
  path,
  redirect: (to: { query: LocationQuery }) => legacyTarget(path, to.query),
}))
