import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createApiClient } from '../../app/composables/useApi'
import { createServerMonitor } from '../../app/utils/server-monitor'

const MINUTE = 60_000

describe('createServerMonitor', () => {
  it('só considera desligado depois de muito tempo sem resposta', () => {
    let time = 0
    let since: number | null = null
    const monitor = createServerMonitor(value => (since = value), () => time)

    const first = monitor.begin()
    expect(since).toBe(0)
    time = 40_000
    first(true)
    expect(since).toBeNull()

    // Rota lenta logo depois: o servidor está ligado.
    const slow = monitor.begin()
    expect(since).toBeNull()
    slow(true)

    time += 20 * MINUTE
    monitor.begin()
    expect(since).toBe(time)
  })
  it('uma resposta basta para as outras chamadas em espera', () => {
    let since: number | null = null
    const monitor = createServerMonitor(value => (since = value), () => 0)
    const a = monitor.begin()
    monitor.begin()
    a(true)
    expect(since).toBeNull()
  })
})

describe('createApiClient com a API acordando', () => {
  beforeEach(() => void vi.useFakeTimers())
  afterEach(() => void vi.useRealTimers())

  const session = { getAccessToken: async () => 'tok', refresh: async () => false, onExpired: async () => {} }
  const setup = (answer: (path: string, count: number) => Response) => {
    const paths: string[] = []
    const fetchImpl: typeof fetch = async (input) => {
      const path = new URL((input as Request).url).pathname
      paths.push(path)
      return answer(path, paths.length)
    }
    return { paths, api: createApiClient('http://api', session, fetchImpl, createServerMonitor(() => {})) }
  }

  it('GET sem resposta consulta /health e tenta de novo quando volta', async () => {
    const { api, paths } = setup((path, count) => {
      if (count < 4) throw new TypeError('Failed to fetch')
      return Response.json(path === '/health' ? { status: 'ok' } : [])
    })
    const result = api.get('/api/v1/symbols')
    await vi.advanceTimersByTimeAsync(7_000)
    await expect(result).resolves.toEqual([])
    expect(paths).toEqual(['/api/v1/symbols', '/health', '/health', '/health', '/api/v1/symbols'])
  })

  it('escrita sem resposta não se repete', async () => {
    const { api, paths } = setup(() => {
      throw new TypeError('Failed to fetch')
    })
    await expect(api.put('/api/v1/preferences', { body: {} })).rejects.toMatchObject({ kind: 'network' })
    expect(paths).toHaveLength(1)
  })
})
