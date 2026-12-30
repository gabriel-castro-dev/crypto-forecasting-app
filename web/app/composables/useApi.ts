import createClient from 'openapi-fetch'
import type { Client, ClientPathsWithMethod, MaybeOptionalInit, MethodResponse } from 'openapi-fetch'
import type { paths } from '~/types/openapi'
import { networkError, normalizeApiError, type ApiError } from '~/utils/api-errors'
import { GIVE_UP_AFTER_MS, HEALTH_EVERY_MS, type ServerMonitor } from '~/utils/server-monitor'

type HttpMethod = 'get' | 'patch' | 'put' | 'post' | 'delete'
type PathsWith<M extends HttpMethod> = ClientPathsWithMethod<Client<paths>, M>
type Init<M extends HttpMethod, P extends PathsWith<M>> = MaybeOptionalInit<paths[P], M>
type Data<M extends HttpMethod, P extends PathsWith<M>> = MethodResponse<Client<paths>, M, P>

export interface ApiClient {
  /** GET tipado: lança `ApiError` em qualquer não-2xx / falha de rede. */
  get: <P extends PathsWith<'get'>>(path: P, init?: Init<'get', P>) => Promise<Data<'get', P>>
  /** PUT tipado: mesma política de auth/erros do GET. */
  patch: <P extends PathsWith<'patch'>>(path: P, init: Init<'patch', P>) => Promise<Data<'patch', P>>
  put: <P extends PathsWith<'put'>>(path: P, init: Init<'put', P>) => Promise<Data<'put', P>>
  /** POST tipado: mesma política de auth/erros do GET. */
  post: <P extends PathsWith<'post'>>(path: P, init?: Init<'post', P>) => Promise<Data<'post', P>>
  /** DELETE tipado: mesma política de auth/erros do GET. */
  delete: <P extends PathsWith<'delete'>>(path: P, init?: Init<'delete', P>) => Promise<Data<'delete', P>>
}

interface SessionProvider {
  getAccessToken: () => Promise<string | null>
  /** Tenta renovar a sessão; devolve true se há sessão válida depois. */
  refresh: () => Promise<boolean>
  /** Sessão irrecuperável: desconecta e redireciona (ux-spec §3.7). */
  onExpired: () => Promise<void>
}

function describe(method: HttpMethod, path: string, init?: { params?: { path?: Record<string, unknown> } }): string {
  let p = path.replace('/api/v1', '')
  for (const [k, v] of Object.entries(init?.params?.path ?? {})) p = p.replace(`{${k}}`, String(v))
  return `${method.toUpperCase()} ${p}`
}

/**
 * Núcleo sem Nuxt (testável): cliente + política de auth/erros.
 * Com `monitor`, também espera a API acordar: um GET sem resposta consulta /health a
 * cada 3 s e tenta mais uma vez quando o servidor volta. Escrita nunca se repete sozinha.
 */
export function createApiClient(baseUrl: string, session: SessionProvider, fetchImpl?: typeof fetch, monitor?: ServerMonitor): ApiClient {
  const raw = createClient<paths>({ baseUrl, fetch: fetchImpl })

  async function serverIsUp(deadline: AbortSignal): Promise<boolean> {
    while (!deadline.aborted) {
      try {
        const health = await (fetchImpl ?? fetch)(new Request(`${baseUrl}/health`, { signal: deadline }))
        if (health.ok) return true
      } catch {
        // Ainda desligado: espera e pergunta de novo.
      }
      await new Promise(resolve => setTimeout(resolve, HEALTH_EVERY_MS))
    }
    return false
  }

  async function request(method: HttpMethod, path: string, init: object | undefined, token: string | null) {
    const headers: Record<string, string> = {}
    if (token) headers.Authorization = `Bearer ${token}`
    const merged = { ...(init ?? {}), headers }
    const fn = { get: raw.GET, put: raw.PUT, patch: raw.PATCH, post: raw.POST, delete: raw.DELETE }[method] as (path: string, init: object) => unknown
    return fn(path, merged) as Promise<{ data?: unknown, error?: unknown, response: Response }>
  }

  let expiring: Promise<void> | null = null

  async function call(method: HttpMethod, path: string, init: object | undefined): Promise<unknown> {
    const label = describe(method, path, init as never)
    const isPublic = path === '/health'
    const callerSignal = (init as { signal?: AbortSignal } | undefined)?.signal
    const deadline = AbortSignal.timeout(GIVE_UP_AFTER_MS)
    const signal = callerSignal ? AbortSignal.any([callerSignal, deadline]) : deadline
    let answered = false
    const finish = isPublic ? undefined : monitor?.begin()

    async function send(token: string | null) {
      const attempt = async () => {
        const res = await request(method, path, { ...init, signal }, token)
        answered = true
        return res
      }
      try {
        return await attempt()
      } catch (cause) {
        // Quem chamou desistiu (ex.: a busca mudou): não é falha da API.
        if (callerSignal?.aborted) throw cause
        const canWait = monitor && method === 'get' && !isPublic && globalThis.navigator?.onLine !== false
        if (!canWait || !(await serverIsUp(signal))) throw networkError(label, cause)
        return await attempt().catch((again) => {
          throw networkError(label, again)
        })
      }
    }

    try {
      let res = await send(isPublic ? null : await session.getAccessToken())

      if (res.response.status === 401 && !isPublic) {
        if (await session.refresh()) res = await send(await session.getAccessToken())
        if (res.response.status === 401) {
          // Uma única expiração por vez, mesmo com N requisições em paralelo.
          expiring ??= session.onExpired().finally(() => {
            expiring = null
          })
          await expiring
          throw normalizeApiError(401, res.error, label)
        }
      }

      if (!res.response.ok) {
        const body = res.error ?? (await res.response.text().catch(() => undefined))
        throw normalizeApiError(res.response.status, body, label)
      }
      return res.data
    } finally {
      finish?.(answered)
    }
  }

  return {
    get: (path, init) => call('get', path, init as object | undefined) as never,
    patch: (path, init) => call('patch', path, init as object | undefined) as never,
    put: (path, init) => call('put', path, init as object | undefined) as never,
    post: (path, init) => call('post', path, init as object | undefined) as never,
    delete: (path, init) => call('delete', path, init as object | undefined) as never,
  }
}

/** Cliente da API para o app: Bearer da sessão Supabase; 401 → refresh → retry → signOut + /login. */
export function useApi(): ApiClient {
  const nuxtApp = useNuxtApp()
  const cached = (nuxtApp as unknown as { _cfApi?: ApiClient })._cfApi
  if (cached) return cached

  const { public: { apiBase } } = useRuntimeConfig()
  const supabase = useSupabaseClient()

  const client = createApiClient(apiBase, {
    async getAccessToken() {
      const { data } = await supabase.auth.getSession()
      return data.session?.access_token ?? null
    },
    async refresh() {
      const { data, error } = await supabase.auth.refreshSession()
      return !error && !!data.session
    },
    async onExpired() {
      const route = useRoute()
      if (route.path !== '/login') {
        useSupabaseCookieRedirect().path.value = route.fullPath
      }
      // A sessão some e o plugin account-guard apaga os dados da pessoa.
      await supabase.auth.signOut()
      await navigateTo({ path: '/login', query: { reason: 'expired' } })
    },
  }, undefined, useServerMonitor())

  ;(nuxtApp as unknown as { _cfApi?: ApiClient })._cfApi = client
  return client
}

export type { ApiError }
