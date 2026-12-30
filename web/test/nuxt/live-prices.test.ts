import { mockNuxtImport, mountSuspended } from '@nuxt/test-utils/runtime'
import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '../../app/utils/api-errors'

const get = vi.hoisted(() => vi.fn())
mockNuxtImport('useApi', () => () => ({ get }))

const answer = (price: number, refresh_in_seconds = 60) => ({
  market_open: true, delay_minutes: 15, refresh_in_seconds,
  quotes: [{ symbol: 'PETR4', kind: 'delayed', price, previous_close: 40, change_pct: 1, trade_date: '2026-12-30', traded_at: '2026-12-30T14:45:00Z', source: 'yahoo' }],
})

function setVisible(visible: boolean) {
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => (visible ? 'visible' : 'hidden') })
  document.dispatchEvent(new Event('visibilitychange'))
}

const open = (market: 'b3' | 'crypto' = 'b3', symbol = 'PETR4') => mountSuspended(defineComponent({
  setup() {
    const { prices } = useLivePrices(market, [symbol])
    return () => h('p', String(prices.value[symbol]?.price ?? 'sem preço'))
  },
}))

beforeEach(() => {
  vi.useFakeTimers()
  setVisible(true)
  get.mockReset()
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('preço da B3', () => {
  it('pergunta de novo quando a API manda e para ao sair da tela', async () => {
    get.mockResolvedValueOnce(answer(41)).mockResolvedValue(answer(42))
    const wrapper = await open()
    await flushPromises()
    expect(wrapper.text()).toBe('41')
    await vi.advanceTimersByTimeAsync(59_000)
    expect(get).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(1_000)
    expect(wrapper.text()).toBe('42')
    wrapper.unmount()
    await vi.advanceTimersByTimeAsync(600_000)
    expect(get).toHaveBeenCalledTimes(2)
  })

  it('com a aba escondida não pergunta; ao voltar, atualiza na hora', async () => {
    get.mockResolvedValue(answer(41))
    const wrapper = await open()
    await flushPromises()
    setVisible(false)
    await vi.advanceTimersByTimeAsync(3_600_000)
    expect(get).toHaveBeenCalledTimes(1)
    setVisible(true)
    await flushPromises()
    expect(get).toHaveBeenCalledTimes(2)
    wrapper.unmount()
  })

  it('com o pregão fechado espera a próxima abertura', async () => {
    get.mockResolvedValue(answer(41, 14 * 3_600))
    const wrapper = await open()
    await flushPromises()
    await vi.advanceTimersByTimeAsync(13 * 3_600_000)
    expect(get).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(3_600_000)
    expect(get).toHaveBeenCalledTimes(2)
    wrapper.unmount()
  })

  it('com o preço do dia desligado, pergunta uma vez e fica com o fechamento', async () => {
    const close = { symbol: 'PETR4', kind: 'close', price: 40, trade_date: '2026-12-29', source: 'stored' }
    get.mockResolvedValue({ market_open: true, delay_minutes: null, refresh_in_seconds: 72_000, quotes: [close] })
    const wrapper = await open()
    await flushPromises()
    await vi.advanceTimersByTimeAsync(3_600_000)
    expect(get).toHaveBeenCalledTimes(1)
    expect(wrapper.text()).toBe('sem preço')
  })

  it('com erro mantém o preço e espaça as tentativas; sem a rota, desiste', async () => {
    get.mockResolvedValueOnce(answer(41)).mockRejectedValue(new ApiError('network', 'fora'))
    const wrapper = await open()
    await flushPromises()
    await vi.advanceTimersByTimeAsync(60_000 + 60_000 + 60_000)
    expect(get).toHaveBeenCalledTimes(3)
    expect(wrapper.text()).toBe('41')
    wrapper.unmount()

    get.mockReset().mockRejectedValue(new ApiError('client', 'não existe', { status: 404 }))
    const old = await open()
    await vi.advanceTimersByTimeAsync(3_600_000)
    expect(get).toHaveBeenCalledTimes(1)
    old.unmount()
  })
})

it('cripto ouve a Binance só com a aba visível e no máximo a cada 2 s', async () => {
  const sockets: FakeSocket[] = []
  class FakeSocket {
    static CONNECTING = 0
    static OPEN = 1
    readyState = 1
    onopen?: () => void
    onmessage?: (event: { data: string }) => void
    onclose?: (event: object) => void
    close = vi.fn()
    constructor(readonly url: string) {
      sockets.push(this)
    }

    say(price: number) {
      this.onmessage?.({ data: JSON.stringify({ E: Date.now(), c: String(price), o: '100' }) })
    }
  }
  vi.stubGlobal('WebSocket', FakeSocket)
  const wrapper = await open('crypto', 'BTCUSDT')
  expect(sockets.map(socket => socket.url)).toEqual(['wss://data-stream.binance.vision/ws/btcusdt@miniTicker'])
  sockets[0]!.say(110)
  sockets[0]!.say(111)
  await nextTick()
  expect(wrapper.text()).toBe('110')
  await vi.advanceTimersByTimeAsync(2_000)
  sockets[0]!.say(112)
  await nextTick()
  expect(wrapper.text()).toBe('112')
  setVisible(false)
  await nextTick()
  expect(sockets[0]!.close).toHaveBeenCalled()
  setVisible(true)
  await nextTick()
  expect(sockets).toHaveLength(2)
  expect(get).not.toHaveBeenCalled()
  wrapper.unmount()
})
