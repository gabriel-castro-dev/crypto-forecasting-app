import AxeBuilder from '@axe-core/playwright'
import type { WebSocketRoute } from '@playwright/test'
import { expect, signedIn, test } from './fixtures'
import { withMarketData } from './market-data'
import { performance, PORTFOLIO, summary, wealthOf, withPortfolio } from './portfolio-data'

/** Preço do momento: atualiza sozinho, diz o atraso e não atrapalha quando falta. */
const NOW = new Date('2026-12-30T15:00:00Z')

const quote = (price: number, traded_at = '2026-12-30T14:45:00Z') => ({
  market_open: true, delay_minutes: 15, refresh_in_seconds: 60,
  quotes: [{ symbol: 'ITUB4', kind: 'delayed', price, previous_close: 38.42, change_pct: (price / 38.42 - 1) * 100, trade_date: '2026-12-30', traded_at, source: 'teste' }],
})

test.beforeEach(async ({ page, api }) => {
  withMarketData(api)
  await page.clock.install({ time: NOW })
  await signedIn(page)
})

test('ativo: o preço muda sozinho e diz o atraso', async ({ page, api }) => {
  api.answers['GET /quotes'] = quote(39)
  await page.goto('/ativo/b3/ITUB4')
  await expect(page.getByText('R$ 39,00')).toBeVisible()
  await expect(page.getByText('Último negócio às 11:45, com atraso de cerca de 15 min.')).toBeVisible()
  await expect(page.getByText('hoje', { exact: true })).toBeVisible()
  // Na carteira: 200 × 39.
  await expect(page.getByText('R$ 7.800,00')).toBeVisible()

  api.answers['GET /quotes'] = quote(40, '2026-12-30T14:46:00Z')
  await page.clock.runFor(61_000)
  await expect(page.locator('.ic-flash', { hasText: 'R$ 40,00' })).toBeVisible()
  await expect(page.getByText('Último negócio às 11:46', { exact: false })).toBeVisible()

  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(violations.map(violation => violation.id)).toEqual([])
})

test('ativo: sem cotação, vale o último fechamento', async ({ page, api }) => {
  api.answers['GET /quotes'] = { ...quote(0), quotes: [{ symbol: 'ITUB4', kind: 'close', price: 38.42, trade_date: '2026-12-29', source: 'stored' }] }
  await page.goto('/ativo/b3/ITUB4')
  await expect(page.getByText('R$ 38,42').first()).toBeVisible()
  await expect(page.getByText('Fechamento de ontem, 29/12.')).toBeVisible()
  await expect(page.getByText(/com atraso/)).toBeHidden()
})

test('carteira: o total acompanha o preço', async ({ page, api }) => {
  const asked: string[] = []
  api.answers['GET /quotes'] = (_route: unknown, url: URL) => {
    asked.push(url.searchParams.get('symbols') ?? '')
    return quote(40)
  }
  await page.goto('/carteira')
  await expect(page.getByRole('region', { name: 'Valor total' }).getByText('R$ 8.000,00')).toBeVisible()
  await expect(page.getByText('Preços de hoje, até 11:45, com atraso de cerca de 15 min.').filter({ visible: true })).toBeVisible()
  expect(asked[0]).toBe('ITUB4')
})

test('Início: o total acompanha o preço do dia, e o resto da tela segue no fechamento', async ({ page, api }) => {
  withPortfolio(api)
  const closing = { ...summary, total: 7684, positions: [{ ...summary.positions[0]!, quantity: 200, price: 38.42, value: 7684, price_date: '2026-12-29' }], session_date: '2026-12-29', last_transaction_date: '2026-12-01' }
  api.answers[`GET ${PORTFOLIO}/summary`] = closing
  // Bolsa e mais R$ 1.000 de renda fixa, que não têm preço do dia.
  api.answers[`GET ${PORTFOLIO}/wealth`] = { ...wealthOf(closing), total: 8684 }
  api.answers['GET /quotes'] = quote(40)
  await page.goto('/')
  await expect(page.getByText('R$ 9.000,00', { exact: true })).toBeVisible()
  await expect(page.getByText(/^\+R\$\s[\d.,]+ hoje$/)).toBeVisible()
  await expect(page.getByText('Preços de hoje, até 11:45, com atraso de cerca de 15 min.')).toBeVisible()
})

test('carteira: sem os fechamentos do ativo principal, explica em vez de mostrar o rendimento', async ({ page, api }) => {
  withPortfolio(api)
  api.answers[`GET ${PORTFOLIO}/performance`] = { ...performance, points: [], awaiting_prices: ['ITUB4'] }
  await page.goto('/carteira?aba=desempenho')
  await expect(page.getByText('O rendimento aparece quando chegarem os fechamentos de ITUB4', { exact: false })).toBeVisible()
})

test('cripto: o preço vem da Binance', async ({ page }) => {
  let socket: WebSocketRoute | undefined
  await page.routeWebSocket('wss://data-stream.binance.vision/ws/ethusdt@miniTicker', (route) => {
    socket = route
  })
  await page.goto('/ativo/crypto/ETHUSDT')
  await expect(page.getByText('no último dia fechado')).toBeVisible()
  await expect.poll(() => socket !== undefined).toBe(true)
  socket!.send(JSON.stringify({ e: '24hrMiniTicker', E: NOW.getTime(), s: 'ETHUSDT', c: '3000.50', o: '2900.00' }))
  await expect(page.getByText('US$ 3.000,50')).toBeVisible()
  await expect(page.getByText('em 24 horas')).toBeVisible()
  await expect(page.getByText('Preço das 12:00, direto da Binance.')).toBeVisible()
})
