import AxeBuilder from '@axe-core/playwright'
import type { Route } from '@playwright/test'
import { expect, reply, signedIn, test, USER } from './fixtures'
import { day, PORTFOLIO, summary, withPortfolio } from './portfolio-data'

const difference = { symbol: 'ITUB4', name: 'Itaú Unibanco', computed_quantity: 180, reported_quantity: 200, reported_date: day(-1) }
const withIssues = (unrecognized: object[], differences: object[]) => ({ ...summary, open_issues: { unrecognized, differences } })

test('Início abre com a cópia do aparelho e oculta só o que é da pessoa', async ({ page, api }) => {
  withPortfolio(api)
  await signedIn(page)
  await page.goto('/')
  await expect(page.getByText('R$ 38.886,90')).toBeVisible()
  await expect(page.getByRole('link', { name: /WEGE3 subiu 1,94%/ })).toBeVisible()
  await expect(page.getByText('Sua carteira rendeu mais que o Ibovespa e menos que o CDI')).toBeVisible()
  await expect(page.getByText('R$ 120,29')).toBeVisible()

  await page.getByRole('button', { name: 'Ocultar valores' }).click()
  await expect(page.getByText('R$ 38.886,90')).toBeHidden()
  await expect(page.getByText('R$ 120,29')).toBeHidden()
  await expect(page.getByText('+0,44%', { exact: false }).first()).toBeVisible()
  await page.getByRole('button', { name: 'Ocultar valores' }).click()

  // Servidor dormindo: a tela inteira abre com os últimos valores e troca sozinha.
  let wake = () => {}
  const awake = new Promise<void>((resolve) => {
    wake = resolve
  })
  api.answers['GET /portfolios'] = async () => {
    await awake
    return [{ id: PORTFOLIO.split('/')[2], name: 'Minha carteira', kind: 'real', created_at: '2026-01-01T00:00:00Z' }]
  }
  api.answers[`GET ${PORTFOLIO}/summary`] = { ...summary, total: 40000 }
  await page.reload()
  await expect(page.getByText('R$ 38.886,90')).toBeVisible()
  await expect(page.getByText(/vistos hoje às .*Atualizando…/)).toBeVisible()
  await expect(page.getByText('R$ 120,29')).toBeVisible()
  wake()
  await expect(page.getByText('R$ 40.000,00')).toBeVisible()
  await expect(page.getByText('Atualizando…')).toBeHidden()
})

test('carteira indisponível: Início continua útil', async ({ page, api }) => {
  api.answers['GET /portfolios'] = reply(503, { detail: 'Carteira ainda não disponível.' })
  api.answers['GET /assets/lists'] = { total: 1, items: [{ market: 'b3', symbol: 'PETR4', name: 'Petrobras', asset_class: 'stock', close: 31.06, change_pct: -2.14, trade_date: day(-1) }] }
  await signedIn(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Sua carteira ainda não está disponível' })).toBeVisible()
  await expect(page.getByRole('link', { name: /PETR4/ })).toBeVisible()
  await page.getByRole('link', { name: 'Olhar o mercado' }).click()
  await expect(page).toHaveURL(/\/descobrir$/)
})

test('uma parte que falha não derruba as outras', async ({ page, api }) => {
  withPortfolio(api)
  api.answers[`GET ${PORTFOLIO}/income`] = reply(503, { detail: 'Ainda não.' })
  api.answers[`GET ${PORTFOLIO}/signals`] = reply(500, 'erro')
  await signedIn(page)
  await page.goto('/')
  await expect(page.getByText('R$ 38.886,90')).toBeVisible()
  await expect(page.getByRole('link', { name: /WEGE3 subiu/ })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Proventos ainda não estão disponíveis' })).toBeVisible()
  await page.goto('/carteira?aba=proventos')
  await expect(page.getByRole('heading', { name: 'Proventos ainda não estão disponíveis' })).toBeVisible()
  await page.getByRole('link', { name: 'O que tenho' }).click()
  await expect(page.getByRole('button', { name: /^ITUB4/ })).toBeVisible()
})

test('próximo passo leva à diferença e "Usar 200" resolve', async ({ page, api }) => {
  withPortfolio(api)
  api.answers[`GET ${PORTFOLIO}/summary`] = withIssues([{ source_symbol: 'ELET3', quantity: 40, first_date: '2021-03-10', suggested_symbol: 'AXIA3' }], [difference])
  let resolved: unknown
  api.answers[`POST ${PORTFOLIO}/resolutions`] = (route: Route) => {
    resolved = route.request().postDataJSON()
    api.answers[`GET ${PORTFOLIO}/summary`] = withIssues([], [difference])
    return { transactions: 2 }
  }
  let adjusted = 0
  api.answers[`POST ${PORTFOLIO}/differences/ITUB4/adjust`] = () => {
    adjusted += 1
    api.answers[`GET ${PORTFOLIO}/summary`] = summary
    return {}
  }
  await signedIn(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Um ativo precisa de você' })).toHaveCount(1)
  await page.getByRole('link', { name: 'Resolver' }).click()
  await page.getByRole('button', { name: 'É AXIA3' }).click()
  await expect(page.getByRole('heading', { name: 'ITUB4: calculamos 180, a B3 informa 200' })).toBeVisible()
  expect(resolved).toEqual([{ source_symbol: 'ELET3', symbol: 'AXIA3', later: false }])
  await page.getByRole('button', { name: 'Usar 200' }).click()
  await expect(page.getByRole('heading', { name: 'Nada para conferir' })).toBeVisible()
  expect(adjusted).toBe(1)
})

test('desdobramento não lançado: o aviso explica, o ajuste entra uma vez só e "Já está certo" esconde', async ({ page, api }) => {
  withPortfolio(api)
  const missing = { symbol: 'ITUB4', name: 'Itaú Unibanco', kind: 'split', ex_date: day(-20), ratio: 2, quantity_before: 200, quantity_after: 400, entry_quantity: 200 }
  api.answers[`GET ${PORTFOLIO}/summary`] = { ...summary, open_issues: { unrecognized: [], differences: [], missing_splits: [missing, { ...missing, symbol: 'WEGE3' }] } }
  const sent: object[] = []
  api.answers[`POST ${PORTFOLIO}/transactions`] = async (route: Route) => {
    sent.push(route.request().postDataJSON())
    if (sent.length === 1) return route.abort()
    api.answers[`GET ${PORTFOLIO}/summary`] = { ...summary, open_issues: { unrecognized: [], differences: [], missing_splits: [{ ...missing, symbol: 'WEGE3' }] } }
    await reply(201, {})(route)
  }
  await signedIn(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'O valor de 2 ativos pode estar errado' })).toBeVisible()
  await expect(page.getByText(/até você importar o arquivo da B3 de novo ou lançar o ajuste/)).toBeVisible()
  await page.getByRole('link', { name: 'Conferir' }).click()
  await expect(page.getByRole('heading', { name: /^ITUB4 teve um desdobramento em/ })).toBeVisible()
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(violations.map(v => v.id)).toEqual([])
  await page.getByRole('button', { name: 'Lançar o ajuste' }).click()
  await expect(page.getByRole('alert')).toContainText('Não sabemos se foi salvo')
  await page.getByRole('button', { name: 'Lançar o ajuste' }).click()
  await expect(page.getByText('Ajuste de ITUB4 lançado.')).toBeVisible()
  expect(sent[0]).toMatchObject({ symbol: 'ITUB4', kind: 'split', quantity: 200, trade_date: missing.ex_date })
  expect(sent[0]).not.toHaveProperty('portfolioId')
  expect(sent[1]).toEqual(sent[0])

  await expect(page.getByRole('heading', { name: /^WEGE3 teve um desdobramento em/ })).toBeVisible()
  await page.getByRole('button', { name: 'Já está certo' }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  await page.goto('/')
  await expect(page.getByText('R$ 38.886,90')).toBeVisible()
  await expect(page.getByRole('heading', { name: /pode estar errado/ })).toHaveCount(0)
})

test('lançar pelo teclado, com recusa da API, corrigir e excluir', async ({ page, api }) => {
  withPortfolio(api)
  const itub = { market: 'b3', symbol: 'ITUB4', name: 'Itaú Unibanco', asset_class: 'stock', currency: 'BRL', forecast_enabled: true }
  const entry = { id: '44444444-4444-4444-8444-444444444444', market: 'b3', symbol: 'ITUB4', name: 'Itaú Unibanco', kind: 'buy', trade_date: '2026-11-20', quantity: 100, price: 31.8, costs: 4.9, amount: null, source: 'manual' }
  api.answers['GET /assets/b3/ITUB4'] = itub
  api.answers[`GET ${PORTFOLIO}/transactions`] = [entry]
  const bodies: unknown[] = []
  api.answers[`POST ${PORTFOLIO}/transactions`] = async (route: Route) => {
    bodies.push(route.request().postDataJSON())
    await (bodies.length === 1 ? reply(409, { detail: 'Você tem 200 ITUB4. Informe até 200.' }) : reply(201, entry))(route)
  }

  await signedIn(page)
  await page.goto('/carteira/lancar?market=b3&symbol=ITUB4')
  await expect(page.getByRole('combobox', { name: 'Ativo' })).toHaveValue('ITUB4, Itaú Unibanco')
  await page.getByRole('radio', { name: 'Venda' }).click()
  await page.getByRole('button', { name: 'Salvar', exact: true }).click()
  await expect(page.getByLabel('Quantidade')).toBeFocused()
  await expect(page.getByLabel('Quantidade')).toHaveAccessibleDescription(/Informe a quantidade/)

  await page.getByLabel('Quantidade').fill('299')
  await page.keyboard.press('ArrowUp')
  await page.getByLabel('Preço por unidade').fill('38,42')
  await expect(page.getByText('R$ 11.526,00')).toBeVisible()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('alert')).toContainText('Você tem 200 ITUB4. Informe até 200.')
  expect(bodies[0]).toMatchObject({ market: 'b3', symbol: 'ITUB4', kind: 'sell', quantity: 300, price: 38.42, costs: 0 })

  await page.getByLabel('Quantidade').fill('50')
  await page.getByRole('button', { name: 'Salvar e incluir outro' }).click()
  await expect(page.getByText('Venda de ITUB4 salva. Pode lançar o próximo.')).toBeVisible()
  await expect(page.getByRole('combobox', { name: 'Ativo' })).toBeFocused()

  let changed: unknown
  api.answers[`PUT ${PORTFOLIO}/transactions/${entry.id}`] = (route: Route) => {
    changed = route.request().postDataJSON()
    return entry
  }
  await page.goto('/carteira/lancar?market=b3&symbol=ITUB4')
  await page.getByRole('button', { name: 'Editar Compra de 20/11' }).click()
  await expect(page.getByRole('heading', { name: 'Corrigir lançamento' })).toBeAttached()
  await page.getByLabel('Quantidade').fill('120')
  await page.getByRole('button', { name: 'Salvar', exact: true }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  expect(changed).toMatchObject({ quantity: 120, price: 31.8, costs: 4.9, trade_date: '2026-11-20' })

  let deleted = 0
  api.answers[`DELETE ${PORTFOLIO}/transactions/${entry.id}`] = async (route: Route) => {
    deleted += 1
    api.answers[`GET ${PORTFOLIO}/transactions`] = []
    await route.fulfill({ status: 204, headers: { 'access-control-allow-origin': '*' } })
  }
  await page.goto('/carteira/lancar?market=b3&symbol=ITUB4')
  await page.getByRole('button', { name: 'Editar Compra de 20/11' }).click()
  await page.getByRole('button', { name: 'Excluir', exact: true }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Excluir' }).click()
  await expect(page.getByText('Compra de 20/11 excluída.')).toBeVisible()
  expect(deleted).toBe(1)
})

test('lançar sem resposta: confere com a mesma chave e não grava duas vezes', async ({ page, api }) => {
  withPortfolio(api)
  api.answers['GET /assets/b3/ITUB4'] = { market: 'b3', symbol: 'ITUB4', name: 'Itaú Unibanco', asset_class: 'stock', currency: 'BRL', forecast_enabled: true }
  api.answers[`GET ${PORTFOLIO}/transactions`] = []
  const sent: { idempotency_key: string, quantity: number }[] = []
  const stored = new Set<string>()
  let lost = true
  api.answers[`POST ${PORTFOLIO}/transactions`] = async (route: Route) => {
    const body = route.request().postDataJSON()
    sent.push(body)
    stored.add(body.idempotency_key)
    // Gravou, mas a resposta se perdeu.
    if (lost) return route.abort()
    await reply(201, {})(route)
  }
  await signedIn(page)
  await page.goto('/carteira/lancar?market=b3&symbol=ITUB4')
  await expect(page.getByRole('combobox', { name: 'Ativo' })).toHaveValue('ITUB4, Itaú Unibanco')
  const fill = async () => {
    await page.getByLabel('Quantidade').fill('10')
    await page.getByLabel('Preço por unidade').fill('38,42')
  }
  await fill()
  await page.getByRole('button', { name: 'Salvar e incluir outro' }).click()
  await expect(page.getByRole('alert')).toContainText('Não sabemos se foi salvo')
  await expect(page.getByLabel('Quantidade')).toBeDisabled()
  await expect(page.getByRole('radio', { name: 'Venda' })).toBeDisabled()
  await expect(page.getByRole('button', { name: /Salvar/ })).toHaveCount(0)

  lost = false
  await page.getByRole('button', { name: 'Conferir' }).click()
  await expect(page.getByText('Compra de ITUB4 salva. Pode lançar o próximo.')).toBeVisible()
  expect(sent).toHaveLength(2)
  expect(sent[1]).toEqual(sent[0])
  expect(stored.size).toBe(1)

  // Outra compra igual, no mesmo dia, é outro lançamento.
  await page.getByRole('combobox', { name: 'Ativo' }).pressSequentially('itub')
  await page.getByRole('option', { name: /ITUB4/ }).click()
  await fill()
  await page.getByRole('button', { name: 'Salvar', exact: true }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  expect(stored.size).toBe(2)
})

test('exportar e apagar a conta encerra a sessão', async ({ page, api }) => {
  withPortfolio(api)
  api.answers['GET /account'] = { email: USER.email, assets_count: 7, transactions_count: 34, orders_count: 0 }
  api.answers['GET /account/export'] = { portfolios: [] }
  let tries = 0
  api.answers['DELETE /account'] = async (route: Route) => {
    tries += 1
    if (tries === 1) await reply(503, { detail: 'Não conseguimos apagar tudo. Tente de novo para terminar.' })(route)
    else await route.fulfill({ status: 204, headers: { 'access-control-allow-origin': '*' } })
  }
  await signedIn(page)
  await page.goto('/')
  await expect(page.getByText('R$ 38.886,90')).toBeVisible()
  await page.goto('/perfil')
  const download = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Baixar arquivo' }).click()
  expect((await download).suggestedFilename()).toBe('investclaro-meus-dados.json')

  await page.getByRole('link', { name: 'Apagar conta' }).click()
  await expect(page.getByText('Vamos apagar sua carteira com 7 ativos e suas preferências.')).toBeVisible()
  const remove = page.getByRole('button', { name: 'Apagar minha conta' })
  await expect(remove).toBeDisabled()
  await page.getByLabel('Digite APAGAR para confirmar').fill('APAGAR')
  await page.keyboard.press('Enter')
  expect(tries).toBe(0)
  await remove.click()
  await expect(page.getByRole('alert')).toContainText('Tente de novo para terminar.')
  await remove.click()
  await expect(page).toHaveURL(/\/login\?reason=deleted$/)
  await expect(page.getByText('Sua conta foi apagada.')).toBeVisible()
  expect(await page.evaluate(() => Object.keys(localStorage).filter(key => key.startsWith('ic:copy') || key.startsWith('sb-')))).toEqual([])
})

test('Início, conferir e apagar conta em claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }) => {
  test.setTimeout(120_000)
  withPortfolio(api)
  api.answers[`GET ${PORTFOLIO}/summary`] = withIssues([], [difference])
  api.answers['GET /account'] = { email: USER.email, assets_count: 7, transactions_count: 34, orders_count: 9 }
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await signedIn(page)

  const check = async (where: string) => {
    const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
    expect(violations.map(v => `${where} ${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
    const size = page.viewportSize()!
    for (const width of size.width < 768 ? [320, size.width] : [820, size.width]) {
      await page.setViewportSize({ ...size, width })
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${where} em ${width}`).toBeLessThanOrEqual(0)
    }
  }
  for (const theme of ['light', 'dark']) {
    api.preferences.theme = theme
    for (const path of ['/', '/carteira/conferir', '/perfil/apagar']) {
      await page.goto(path)
      await expect(page.locator('html')).toHaveClass(new RegExp(theme))
      await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
      await check(`${theme} ${path}`)
    }
  }
})
