import { test as base, type Page, type Route } from '@playwright/test'

export { expect } from '@playwright/test'

const SUPABASE = 'https://example.supabase.co'
const API = 'http://localhost:8000'
const CORS = { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*' }

export const USER = { id: '11111111-1111-4111-8111-111111111111', email: 'marina@exemplo.com', aud: 'authenticated', role: 'authenticated', app_metadata: {}, user_metadata: {}, created_at: '2026-01-01T00:00:00Z' }

function fakeSession() {
  const part = (value: object) => Buffer.from(JSON.stringify(value)).toString('base64url')
  const expires = Math.floor(Date.now() / 1000) + 86_400
  const token = `${part({ alg: 'HS256', typ: 'JWT' })}.${part({ sub: USER.id, email: USER.email, exp: expires, iat: expires - 86_400 })}.${Buffer.from('teste').toString('base64url')}`
  return { access_token: token, refresh_token: 'teste', token_type: 'bearer', expires_in: 86_400, expires_at: expires, user: USER }
}

type Answer = unknown | ((route: Route, url: URL) => unknown | Promise<unknown>)

const ASSETS = [
  { market: 'b3', symbol: 'PETR4', name: 'Petrobras', asset_class: 'stock', currency: 'BRL', forecast_enabled: true },
  { market: 'b3', symbol: 'ITUB4', name: 'Itaú Unibanco', asset_class: 'stock', currency: 'BRL', forecast_enabled: true },
  { market: 'crypto', symbol: 'BTCUSDT', name: 'Bitcoin', asset_class: 'crypto', currency: 'USDT', forecast_enabled: true },
]

/** 200 velas em onda, da mais nova para a mais antiga, como a API responde. */
function candles(seconds: number) {
  const last = Date.parse('2026-12-29T00:00:00Z')
  return Array.from({ length: 200 }, (_, i) => {
    const open = 95_000 + Math.sin(i / 9) * 4_000
    const close = open + Math.cos(i / 3) * 600
    return { symbol: 'BTCUSDT', open_time: new Date(last - i * seconds * 1_000).toISOString(), open, close, high: Math.max(open, close) + 300, low: Math.min(open, close) - 300, volume: 900 + (i % 7) * 60 }
  })
}

/**
 * API de mentira. Cada chave é `MÉTODO /caminho` sem `/api/v1`; o valor é o JSON da resposta ou uma
 * função que recebe a rota (para responder com outro status, demorar ou guardar o que foi enviado).
 * O que não está aqui responde 404, como a API de verdade faz com rota que não existe.
 */
export class FakeApi {
  preferences: Record<string, unknown> = {
    display_name: 'Marina Duarte', email: USER.email, phone: '+5511912345678', theme: 'system', default_market: 'b3', advanced_mode: false,
    notifications: { enabled: true, channel: 'email', topics: { forecast_gap: true, volume_movers: false, volatility: false, model_runs: false } },
    chart: { hollow_up_candles: true },
  }

  /** Corpo de cada PUT /preferences recebido. */
  saved: Record<string, unknown>[] = []

  answers: Record<string, Answer> = {
    'GET /health': { status: 'ok', version: 'teste' },
    'GET /preferences': () => this.preferences,
    'PUT /preferences': (route: Route) => {
      const body = route.request().postDataJSON() as Record<string, unknown>
      this.saved.push(body)
      return this.preferences = { ...body, email: USER.email }
    },
    'GET /assets': (_route: Route, url: URL) => {
      const q = (url.searchParams.get('q') ?? '').toLowerCase()
      return ASSETS.filter(asset => `${asset.symbol} ${asset.name}`.toLowerCase().includes(q))
    },
    'GET /assets/b3/PETR4': { ...ASSETS[0], change_pct: -2.14, volatility_level: 'medium', last_bar: { trade_date: '2026-12-29', open: 31.5, high: 31.9, low: 30.8, close: 31.06, adj_close: 31.06, volume: 41_000_000, source: 'teste' } },
    'GET /assets/crypto/BTCUSDT': { ...ASSETS[2], change_pct: 1.12, volatility_level: 'high', last_bar: { trade_date: '2026-12-29', open: 97_000, high: 99_000, low: 96_500, close: 98_123.4, adj_close: 98_123.4, volume: 1_000, source: 'teste' } },
    'GET /symbols': [{ symbol: 'BTCUSDT', tracked: true, created_at: null }],
    'GET /tickers/24h': [],
    'GET /forecasts': [],
    'GET /klines/1h': candles(3_600),
    'GET /klines/1d': candles(86_400),
    'GET /features/1h': [],
    'GET /features/1d': [],
    'GET /insights/daily-reading': { date: '2026-12-29', generated_at: '2026-12-30T00:10:00Z', model: 'teste', text: 'O Bitcoin subiu 1,1% no dia. O volume ficou perto da média da semana.', disclaimer: 'É um cenário, não uma promessa.' },
  }

  async attach(page: Page) {
    // Rede de segurança: nada sai para a internet.
    await page.route(url => url.hostname !== 'localhost', route => route.abort())
    await page.route(`${SUPABASE}/auth/v1/**`, (route) => {
      const path = new URL(route.request().url()).pathname
      if (route.request().method() === 'OPTIONS') return route.fulfill({ status: 204, headers: CORS })
      if (path.endsWith('/token')) {
        const { password } = route.request().postDataJSON() as { password?: string }
        if (password === 'errada') return route.fulfill({ status: 400, headers: CORS, json: { code: 'invalid_credentials', message: 'Invalid login credentials' } })
        return route.fulfill({ headers: CORS, json: fakeSession() })
      }
      if (path.endsWith('/user')) return route.fulfill({ headers: CORS, json: USER })
      return route.fulfill({ status: 200, headers: CORS, json: {} })
    })
    await page.route(`${API}/**`, async (route) => {
      const request = route.request()
      if (request.method() === 'OPTIONS') return route.fulfill({ status: 204, headers: CORS })
      const url = new URL(request.url())
      const answer = this.answers[`${request.method()} ${url.pathname.replace('/api/v1', '')}`]
      if (answer === undefined) return route.fulfill({ status: 404, headers: CORS, json: { detail: 'Not Found' } })
      const body = typeof answer === 'function' ? await answer(route, url) : answer
      // Função que já respondeu por conta própria não devolve nada.
      if (body !== undefined) await route.fulfill({ headers: CORS, json: body })
    })
  }
}

/** Resposta com outro status, para usar dentro de `answers`. */
export function reply(status: number, json: unknown) {
  return async (route: Route) => {
    await route.fulfill({ status, headers: CORS, json })
  }
}

/** Abre o site já com sessão, sem passar pelo login. */
export async function signedIn(page: Page) {
  const session = JSON.stringify(fakeSession())
  await page.addInitScript((value) => {
    // Só na primeira carga: depois de sair, recarregar não pode trazer a sessão de volta.
    if (sessionStorage.getItem('e2e-session')) return
    sessionStorage.setItem('e2e-session', '1')
    localStorage.setItem('sb-example-auth-token', value)
  }, session)
}

export const test = base.extend<{ api: FakeApi }>({
  api: [async ({ page }, use) => {
    const api = new FakeApi()
    await api.attach(page)
    await use(api)
  }, { auto: true }],
})
