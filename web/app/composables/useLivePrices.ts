import { useDocumentVisibility, useWebSocket } from '@vueuse/core'
import type { MaybeRefOrGetter } from 'vue'
import type { Market } from '~/types/api'
import type { Summary } from '~/types/portfolio'
import { ApiError } from '~/utils/api-errors'
import { applyPrices, cryptoNote, fromBinance, fromQuotes, latestTrade, priceNote, pricesNote, type LivePrice, type LivePrices } from '~/utils/live-prices'

/** Limite da API por chamada. As posições vêm da maior para a menor. */
const MAX_SYMBOLS = 40
const RETRY_MS = 60_000
/** A Binance manda um preço por segundo; mais rápido que isto só distrai. */
const CRYPTO_EVERY_MS = 2_000
const BINANCE = 'wss://data-stream.binance.vision/ws'

/**
 * Preços do momento, só enquanto a aba está visível (ADR-0015). Na B3, pergunta à API quando ela
 * diz que pode haver preço novo: a cada minuto com o pregão aberto e só na próxima abertura com
 * ele fechado. Em cripto, o navegador ouve a Binance. Sem resposta, `prices` fica como está e a
 * tela segue com o último fechamento.
 */
export function useLivePrices(market: Market, symbols: MaybeRefOrGetter<readonly string[]>) {
  return market === 'crypto' ? useBinancePrices(symbols) : useB3Prices(symbols)
}

function useB3Prices(symbols: MaybeRefOrGetter<readonly string[]>) {
  const api = useApi()
  const visibility = useDocumentVisibility()
  const prices = shallowRef<LivePrices>({})
  const delayMinutes = ref(15)
  const marketOpen = ref(false)

  const wanted = computed(() => toValue(symbols).slice(0, MAX_SYMBOLS).join(','))
  let timer: ReturnType<typeof setTimeout> | undefined
  let nextAt = 0
  let failures = 0
  let asking = false
  let stopped = false

  async function run() {
    clearTimeout(timer)
    if (asking || stopped || !wanted.value || visibility.value !== 'visible') return
    const wait = nextAt - Date.now()
    if (wait > 0) {
      timer = setTimeout(run, wait)
      return
    }
    asking = true
    const asked = wanted.value
    try {
      const answer = await api.get('/api/v1/quotes', { params: { query: { symbols: asked } } })
      if (stopped) return
      failures = 0
      // Mudou a lista enquanto a resposta vinha: pergunta de novo, já.
      nextAt = asked === wanted.value ? Date.now() + answer.refresh_in_seconds * 1_000 : 0
      prices.value = fromQuotes(answer)
      delayMinutes.value = answer.delay_minutes ?? 0
      marketOpen.value = answer.market_open
    } catch (error) {
      // API publicada antes desta rota existir: não há o que tentar de novo.
      if (error instanceof ApiError && error.status === 404) stopped = true
      nextAt = Date.now() + RETRY_MS * 2 ** Math.min(failures, 4)
      failures += 1
    } finally {
      asking = false
    }
    void run()
  }

  watch(wanted, () => {
    nextAt = 0
    void run()
  }, { immediate: true })
  watch(visibility, () => void run())
  onScopeDispose(() => {
    stopped = true
    clearTimeout(timer)
  })

  return { prices, delayMinutes, marketOpen }
}

function useBinancePrices(symbols: MaybeRefOrGetter<readonly string[]>) {
  const visibility = useDocumentVisibility()
  const prices = shallowRef<LivePrices>({})
  // Só a tela de um ativo usa cripto; a carteira é da B3.
  const symbol = computed(() => toValue(symbols)[0] ?? '')
  let shownAt = 0

  const { open, close } = useWebSocket(() => `${BINANCE}/${symbol.value.toLowerCase()}@miniTicker`, {
    immediate: false,
    autoConnect: false,
    autoReconnect: { delay: retries => Math.min(60_000, 2_000 * 2 ** retries) },
    onMessage: (_socket, event) => {
      if (Date.now() - shownAt < CRYPTO_EVERY_MS) return
      const price = fromBinance(String(event.data))
      if (!price) return
      shownAt = Date.now()
      prices.value = { [symbol.value]: price }
    },
  })
  watch(visibility, now => (now === 'visible' && symbol.value ? open() : close()), { immediate: true })

  return { prices, delayMinutes: ref(0), marketOpen: ref(true) }
}

/** Preço do momento de um ativo, quando é mais novo que o fechamento em `closeDay`. */
export function useLivePrice(market: Market, symbol: string, closeDay: MaybeRefOrGetter<string | null | undefined>) {
  const { prices, delayMinutes, marketOpen } = useLivePrices(market, [symbol])
  const price = computed<LivePrice | null>(() => {
    const live = prices.value[symbol]
    return live && (market === 'crypto' || live.day > (toValue(closeDay) ?? '')) ? live : null
  })
  const note = computed(() => {
    if (!price.value) return null
    const { at } = price.value
    return market === 'crypto' ? cryptoNote(at) : priceNote({ at, delayMinutes: delayMinutes.value, marketOpen: marketOpen.value })
  })
  return { price, note }
}

/** A carteira com os preços do momento. `note` é nulo enquanto valem os do fechamento. */
export function useLivePortfolio(source: Ref<Summary | null>) {
  const { prices, delayMinutes, marketOpen } = useLivePrices('b3', () => source.value?.positions.map(position => position.symbol) ?? [])
  const summary = computed(() => source.value && applyPrices(source.value, prices.value))
  const note = computed(() => {
    const at = summary.value && latestTrade(summary.value)
    return at ? pricesNote({ at, delayMinutes: delayMinutes.value, marketOpen: marketOpen.value }) : null
  })
  return { summary, note }
}
