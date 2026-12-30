import AxeBuilder from '@axe-core/playwright'
import type { Page, Route } from '@playwright/test'
import type { OrderIn } from '../../app/types/orders'
import { expect, reply, signedIn, test } from './fixtures'
import { withMarketData } from './market-data'
import { NOW, notReady, ORDERS, serveOrders } from './orders-data'
import { bell, notices } from './home-data'
import { PORTFOLIO, summary as portfolioSummary, wealthOf, withPortfolio } from './portfolio-data'

const summary = (page: Page) => page.getByRole('region', { name: 'Resumo' })
const simulatedTag = (page: Page) => page.getByRole('main').getByText('Simulado', { exact: true })

async function hideValues(page: Page) {
  await page.addInitScript(() => localStorage.setItem('ic:hide-values', 'true'))
}

test.beforeEach(async ({ page }) => {
  await page.clock.setFixedTime(NOW)
  await signedIn(page)
})

test('simular: resumo, confirmação e lista, sempre com o selo', async ({ page, api }) => {
  const { sent } = serveOrders(api)
  await page.goto('/ordens/nova?market=b3&symbol=ITUB4&side=buy&modo=simular')
  await expect(summary(page)).toContainText('Comprar 100 ITUB4')
  await expect(summary(page)).toContainText('R$ 3.843,15')
  await expect(summary(page)).toContainText('Se fosse de verdade, ITUB4 iria de 19,8% para 27,0%')
  await expect(summary(page)).toContainText('Executa na abertura de hoje, 30/12, às 10h.')
  await expect(simulatedTag(page)).toBeVisible()

  await page.getByLabel('Quantas ações').press('ArrowUp')
  await expect(summary(page)).toContainText('Comprar 101 ITUB4')
  await page.getByRole('button', { name: 'Confirmar simulação' }).dblclick()

  await expect(page.getByRole('heading', { name: 'Simulação confirmada' })).toBeAttached()
  await expect(simulatedTag(page)).toBeVisible()
  await expect(page.getByRole('main')).toContainText('O resultado aparece aqui amanhã cedo')
  await expect(page.getByRole('button', { name: /Copiar/ })).toHaveCount(0)
  await expect(page.getByRole('link', { name: 'Já executei' })).toHaveCount(0)
  expect(sent).toHaveLength(1)
  expect(sent[0]).toMatchObject({ executor: 'simulated', symbol: 'ITUB4', quantity: 101 })
  expect(sent[0]!.idempotency_key).toMatch(/^[0-9a-f-]{36}$/)

  await page.getByRole('link', { name: 'Ver simulações' }).click()
  await expect(page.getByRole('radio', { name: 'Simulação' })).toBeChecked()
  await expect(page.getByRole('link', { name: /Simulação: Comprar 101 ITUB4/ })).toBeVisible()
})

test('da página do ativo até a ordem confirmada, simulada e preparada', async ({ page, api }) => {
  withMarketData(api)
  const { sent } = serveOrders(api)
  await page.goto('/ativo/b3/ITUB4')
  await page.getByRole('link', { name: 'Simular' }).click()
  await expect(page.getByRole('radio', { name: 'Simular' })).toBeChecked()
  await expect(page.getByRole('main').getByRole('link', { name: /ITUB4/ }).filter({ visible: true })).toHaveAttribute('href', '/ativo/b3/ITUB4')
  await page.getByRole('button', { name: 'Confirmar simulação' }).click()
  await expect(page.getByRole('heading', { name: 'Simulação confirmada' })).toBeAttached()

  await page.goBack()
  await expect(page).toHaveURL(/\/ativo\/b3\/ITUB4$/)
  await page.getByRole('link', { name: 'Preparar ordem' }).click()
  await expect(page.getByRole('radio', { name: 'Preparar para a corretora' })).toBeChecked()
  await page.getByRole('button', { name: 'Preparar ordem' }).click()
  await expect(page.getByRole('heading', { name: 'Ordem pronta' })).toBeAttached()
  expect(sent.map(body => body.executor)).toEqual(['simulated', 'prepared'])
})

test('Simular e o Placar não apagam de onde a pessoa veio', async ({ page, api }) => {
  withMarketData(api)
  withPortfolio(api)
  serveOrders(api)
  const back = (name: string) => page.getByRole('main').getByRole('link', { name: new RegExp(`^(Voltar para )?${name}$`) }).filter({ visible: true })
  await page.goto('/carteira')
  await page.getByRole('button', { name: /^ITUB4/ }).click()
  await page.getByRole('link', { name: 'Ver a página de ITUB4' }).click()
  await expect(back('Carteira')).toBeVisible()
  await page.getByRole('link', { name: 'Simular' }).click()
  await back('ITUB4').click()
  await expect(back('Carteira')).toBeVisible()
  await page.getByRole('link', { name: /placar|acertamos/ }).click()
  await back('ITUB4').click()
  await back('Carteira').click()
  await expect(page).toHaveURL(/\/carteira$/)
})

test('informar em reais confirma a quantidade que o servidor devolveu', async ({ page, api }) => {
  const { sent } = serveOrders(api)
  await page.goto('/ordens/nova?symbol=ITUB4')
  await page.getByRole('button', { name: 'Informar em reais' }).click()
  await page.getByLabel('Quanto usar').fill('1.000,00')
  await expect(summary(page)).toContainText('Comprar 26 ITUB4')
  await page.getByRole('button', { name: 'Confirmar simulação' }).click()
  await expect.poll(() => sent.length).toBe(1)
  expect(sent[0]).toMatchObject({ quantity: 26 })
  expect(sent[0]).not.toHaveProperty('amount')
})

test('preparar 150: duas ordens para copiar, e só "Já executei" muda a carteira', async ({ page, api, context }, info) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  const { sent, executed } = serveOrders(api, { orders: [] })
  await page.goto('/ordens/nova?symbol=ITUB4&modo=preparar')
  await page.getByLabel('Quantas ações').fill('150')
  await page.getByRole('radio', { name: 'Definir um limite' }).click()
  await expect(page.getByLabel('Limite por ação')).toHaveValue('38,42')
  await page.getByLabel('Limite por ação').fill('38,00')
  await expect(summary(page)).toContainText('Na corretora são duas ordens: 100 em ITUB4 e 50 em ITUB4F.')
  await expect(simulatedTag(page)).toHaveCount(0)
  await page.getByRole('button', { name: 'Preparar ordem' }).click()

  await expect(page.getByRole('heading', { name: 'Ordem pronta' })).toBeAttached()
  await expect(simulatedTag(page)).toHaveCount(0)
  await page.getByRole('button', { name: 'Copiar código da 2ª ordem' }).click()
  await expect(page.getByText('Copiado')).toBeVisible()
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe('ITUB4F')
  await page.getByRole('button', { name: 'Copiar preço' }).click()
  await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe('38,00')
  expect(sent[0]).toMatchObject({ executor: 'prepared', quantity: 150, limit_price: 38, order_type: 'limit' })
  expect(executed).toHaveLength(0)

  await page.getByRole('link', { name: 'Já executei' }).click()
  await expect(page.getByRole('textbox', { name: 'Quantidade' })).toHaveValue('150')
  await expect(page.getByLabel('Preço por unidade')).toHaveValue('38,00')
  await page.getByLabel('Preço por unidade').fill('')
  await page.getByRole('button', { name: 'Atualizar carteira' }).click()
  await expect(page.getByLabel('Preço por unidade')).toBeFocused()
  await page.getByLabel('Preço por unidade').fill('37,90')
  await page.getByRole('button', { name: 'Atualizar carteira' }).click()
  await expect(page.getByText('Carteira atualizada')).toBeVisible()
  expect(executed).toEqual([{ quantity: 150, price: 37.9, date: '2026-12-30' }])
  expect(info.errors).toEqual([])
})

test('do Início: ordem pendente, "Já executei" e a carteira atualizada', async ({ page, api }) => {
  withPortfolio(api)
  const { executed } = serveOrders(api)
  // A Carteira soma os papéis: o que a ordem mudou aparece no papel e no total.
  const [first, ...others] = portfolioSummary.positions
  const after = { ...portfolioSummary, total: 98_765.43, positions: [{ ...first!, value: first!.value + 98_765.43 - portfolioSummary.total }, ...others] }
  const now = () => (executed.length ? after : portfolioSummary)
  api.answers[`GET ${PORTFOLIO}/summary`] = now
  api.answers[`GET ${PORTFOLIO}/wealth`] = () => wealthOf(now())
  const waiting = { ...notices[0]!, target: { screen: 'order', order_id: ORDERS[0]!.id } }
  api.answers['GET /notifications'] = () => (executed.length ? bell([], []) : bell([waiting] as typeof notices, [waiting.key]))
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Você executou a ordem de WEGE3?' })).toBeVisible()
  await expect(page.getByRole('main')).not.toContainText(/simulad/i)

  await page.getByRole('link', { name: 'Já executei' }).click()
  await expect(page.getByRole('heading', { name: 'Como a ordem foi executada?' })).toBeAttached()
  await page.getByLabel('Preço por unidade').fill('46,20')
  await page.getByRole('button', { name: 'Atualizar carteira' }).click()
  await expect(page.getByText('Carteira atualizada')).toBeVisible()
  expect(executed).toEqual([{ quantity: 150, price: 46.2, date: '2026-12-30' }])

  await page.getByRole('link', { name: 'Ver carteira' }).click()
  await expect(page.getByText('R$ 98.765,43')).toBeVisible()
  await expect(page.getByRole('main')).not.toContainText(/simulad/i)
  await page.getByRole('navigation', { name: 'Principal' }).getByRole('link', { name: 'Início' }).click()
  await expect(page.getByText('R$ 98.765,43')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Você executou a ordem de WEGE3?' })).toHaveCount(0)
})

test('já executei: negócio igual ao da B3 vira pergunta, e as duas respostas funcionam', async ({ page, api }) => {
  withPortfolio(api)
  const id = ORDERS[0]!.id
  const sent: Record<string, unknown>[] = []
  function serveWithDoubt() {
    serveOrders(api)
    const save = api.answers[`POST /orders/${id}/executed`] as (route: Route) => unknown
    api.answers[`POST /orders/${id}/executed`] = async (route: Route) => {
      const body = route.request().postDataJSON()
      sent.push(body)
      if (body.date === '2026-12-29' || body.is_another_trade) return save(route)
      await reply(409, { detail: 'Você já importou.', code: 'possible_duplicate', trade_date: '2026-12-29' })(route)
    }
  }
  for (const [answer, expected] of [['Sim, é o mesmo', { date: '2026-12-29' }], ['Foi outro negócio', { date: '2026-12-30', is_another_trade: true }]] as const) {
    serveWithDoubt()
    await page.goto(`/ordens/${id}/executada`)
    await page.getByRole('button', { name: 'Atualizar carteira' }).click()
    await expect(page.getByRole('heading', { name: 'É o mesmo negócio de 29/12?' })).toBeVisible()
    const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
    expect(violations.map(v => v.id)).toEqual([])
    await page.getByRole('button', { name: answer }).click()
    await expect(page.getByText('Carteira atualizada')).toBeVisible()
    expect(sent.at(-1)).toMatchObject(expected)
  }
})

test('sem resposta ao confirmar: trava o formulário e repete a mesma chave', async ({ page, api }) => {
  const fake = serveOrders(api)
  let fail = true
  api.answers['POST /orders'] = async (route: Route) => {
    const saved = fake.place(route.request().postDataJSON() as OrderIn)
    if (!fail) return saved
    fail = false
    await route.abort()
  }
  await page.goto('/ordens/nova?symbol=ITUB4')
  await page.getByRole('button', { name: 'Confirmar simulação' }).click()
  await expect(page.getByRole('alert')).toContainText('Não sabemos se a ordem foi salva')
  await expect(page.getByLabel('Quantas ações')).toBeDisabled()
  await page.getByRole('button', { name: 'Conferir' }).click()
  await expect(page.getByRole('heading', { name: 'Simulação confirmada' })).toBeAttached()
  expect(fake.sent).toHaveLength(2)
  expect(fake.sent[1]).toEqual(fake.sent[0])
  expect(fake.created.size).toBe(1)
})

test('com valores ocultos, ninguém confirma sem ver o total', async ({ page, api }) => {
  const { sent } = serveOrders(api)
  await hideValues(page)
  await page.goto('/ordens/nova?symbol=ITUB4')
  await expect(summary(page)).toContainText('Comprar 100 ITUB4')
  await expect(summary(page)).not.toContainText('3.843,15')
  await expect(page.getByRole('button', { name: 'Confirmar simulação' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Mostrar valores' }).click()
  await expect(summary(page)).toContainText('R$ 3.843,15')
  expect(sent).toHaveLength(0)
  await page.getByRole('button', { name: 'Confirmar simulação' }).click()
  await expect.poll(() => sent.length).toBe(1)

  await page.goto('/ordens?tipo=simulacao')
  await expect(page.getByText('Saldo livre')).toBeVisible()
  for (const amount of ['3.880,17', '3.843,15', '2.452,00', '2.276,68']) await expect(page.getByRole('main')).not.toContainText(amount)
})

test('venda abre com o que a pessoa tem; a recusa explica e bloqueia', async ({ page, api }) => {
  serveOrders(api)
  await page.goto('/ordens/nova?symbol=ITUB4&side=sell&modo=preparar')
  await expect(page.getByLabel('Quantas ações')).toHaveValue('200')
  await page.getByLabel('Quantas ações').fill('300')
  await expect(page.getByRole('alert')).toContainText('Você tem 200 ITUB4. Informe até 200.')
  await expect(page.getByRole('button', { name: 'Preparar ordem' })).toBeDisabled()
})

test('cripto só simula, em dólar, às 21h', async ({ page, api }) => {
  const { sent } = serveOrders(api)
  await page.goto('/ordens/nova?market=crypto&symbol=BTCUSDT&modo=preparar')
  await expect(page.getByText('Em cripto, por enquanto, só simulação')).toBeVisible()
  await expect(page.getByRole('radio', { name: 'Preparar para a corretora' })).toHaveCount(0)
  await page.getByLabel('Quanto usar').fill('500')
  await expect(summary(page)).toContainText('Executa hoje, 30/12, às 21h.')
  await expect(summary(page)).toContainText('US$ 500,00')
  await page.getByRole('button', { name: 'Confirmar simulação' }).click()
  await expect.poll(() => sent.length).toBe(1)
  expect(sent[0]).toMatchObject({ executor: 'simulated', market: 'crypto', symbol: 'BTCUSDT' })
  await expect(page.getByRole('heading', { name: /^Comprar .* BTC$/ })).toBeVisible()
  await expect(page.getByRole('main')).not.toContainText('BTCUSDT')
})

test('trocar o ativo pelo teclado refaz o resumo e volta ao tamanho inicial', async ({ page, api }) => {
  serveOrders(api)
  await page.goto('/ordens/nova?symbol=ITUB4')
  await page.getByLabel('Quantas ações').fill('7')
  await expect(summary(page)).toContainText('Comprar 7 ITUB4')
  const asset = page.getByRole('combobox', { name: 'Ativo' })
  await asset.fill('btc')
  await expect(page.getByRole('option', { name: /BTC\s*Bitcoin/ })).toBeVisible()
  await page.keyboard.press('ArrowDown')
  await page.keyboard.press('Enter')
  await expect(page.getByText('Informe o valor para ver o resumo.')).toBeVisible()
  await page.getByLabel('Quanto usar').fill('100')
  await expect(asset).toHaveValue('BTC, Bitcoin')
  await expect(summary(page)).toContainText('BTC')
  await expect(page.getByRole('main')).not.toContainText('BTCUSDT')
})

test('ordens: real e simulado em listas que não se misturam', async ({ page, api }) => {
  serveOrders(api)
  await page.goto('/ordens')
  await expect(page.getByRole('radio', { name: 'Para a corretora' })).toBeChecked()
  await expect(page.getByRole('heading', { name: 'Comprar 150 WEGE3' })).toBeVisible()
  await expect(simulatedTag(page)).toHaveCount(0)
  await expect(page.getByRole('main')).not.toContainText('VALE3')
  await expect(page.getByRole('link', { name: 'Já executei: Comprar 30 BBAS3' })).toBeVisible()

  await page.getByRole('radio', { name: 'Simulação' }).click()
  await expect(page).toHaveURL(/tipo=simulacao/)
  await expect(simulatedTag(page)).toBeVisible()
  await expect(page.getByRole('main')).toContainText('Dinheiro fictício, separado da sua carteira')
  await expect(page.getByRole('main')).not.toContainText('WEGE3')
  await page.getByRole('radio', { name: 'Cripto' }).click()
  await expect(page.getByRole('main')).toContainText('US$ 2.000,00')
  await expect(page.getByRole('main')).not.toContainText('R$ 3.880,17')
})

test('tabelas ausentes: as telas avisam antes de a pessoa preencher', async ({ page, api }) => {
  serveOrders(api)
  for (const route of ['GET /orders', 'GET /simulations', 'POST /orders/preview']) api.answers[route] = notReady
  await page.goto('/ordens')
  await expect(page.getByRole('heading', { name: 'Ordens ainda não estão disponíveis' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Nova ordem' })).toHaveCount(0)
  await page.goto('/ordens/nova?symbol=ITUB4')
  await expect(page.getByRole('heading', { name: 'Ordens ainda não estão disponíveis' })).toBeVisible()
  await expect(page.getByLabel('Quantas ações')).toBeDisabled()
  await expect(summary(page)).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Confirmar simulação' })).toHaveCount(0)
})

for (const theme of ['light', 'dark'] as const) {
  test(`telas de ordens sem falha de acesso nem rolagem lateral (${theme})`, async ({ page, api }) => {
    test.slow()
    serveOrders(api)
    const paths = ['/ordens', '/ordens?tipo=simulacao', '/ordens/nova?symbol=ITUB4', '/ordens/nova?symbol=ITUB4&modo=preparar', ...[0, 1, 3, 5].map(i => `/ordens/${ORDERS[i]!.id}`), `/ordens/${ORDERS[0]!.id}/executada`]
    api.preferences.theme = theme
    for (const path of paths) {
      await page.goto(path)
      await expect(page.locator('html')).toHaveClass(new RegExp(theme))
      await expect(page.locator('main :is(h2, form)').first()).toBeVisible()
      await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
      const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
      expect(violations.map(v => `${path} ${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
      for (const width of [320, 820, page.viewportSize()!.width]) {
        const size = page.viewportSize()!
        await page.setViewportSize({ width, height: size.height })
        expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${path} em ${width}`).toBeLessThanOrEqual(0)
        await page.setViewportSize(size)
      }
    }
  })
}
