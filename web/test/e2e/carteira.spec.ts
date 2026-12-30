import AxeBuilder from '@axe-core/playwright'
import type { Route } from '@playwright/test'
import { expect, reply, signedIn, test } from './fixtures'
import { CDB, fixedIncome, funds, LCI, LIG, movements, withHoldings, withoutPrice, withSmallHoldings } from './holdings-data'
import { empty, PORTFOLIO, PORTFOLIO_ID, withoutPortfolio } from './portfolio-data'

const PAPERS = `${PORTFOLIO}/fixed-income`
const gone = async (route: Route) => {
  await route.fulfill({ status: 204, headers: { 'access-control-allow-origin': '*' } })
}

test('tudo junto: total, blocos que filtram e a ficha de cada tipo', async ({ page, api }) => {
  withHoldings(api)
  await signedIn(page)
  await page.goto('/carteira')
  await expect(page.getByText('R$ 86.370,14').first()).toBeVisible()
  await expect(page.getByText('+R$ 9.882,24').first()).toBeVisible()

  const list = page.getByRole('group', { name: 'Seus papéis' })
  const stocks = list.getByRole('button', { name: /^Ações/ })
  await stocks.click()
  await expect(stocks).toHaveAttribute('aria-pressed', 'true')
  await expect(list.getByRole('button', { name: /Banco Litoral/ })).toHaveCount(0)
  await stocks.click()

  // Renda fixa: vencimento, taxa calculada e imposto.
  const lci = list.getByRole('button', { name: /^LCI/ })
  await lci.click()
  const sheet = page.getByRole('complementary', { name: LCI.name }).or(page.getByRole('dialog', { name: LCI.name }))
  await expect(sheet.getByText('Vence em 23 dias.')).toBeVisible()
  await expect(sheet.getByText(/Cerca de R\$\s8\.690,00 voltam para a sua conta, sem imposto de renda/)).toBeVisible()
  await expect(sheet.getByText('94% do CDI')).toBeVisible()
  await expect(sheet.getByText('calculada pelo app')).toBeVisible()
  await expect(sheet.getByText('Isento')).toBeVisible()
  await expect(sheet.getByText('Movimentação da B3')).toBeVisible()
  await expect(sheet.getByRole('link', { name: 'Corrigir taxa e vencimento' })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(sheet).toHaveCount(0)
  await expect(lci).toBeFocused()

  await list.getByRole('button', { name: /^Litoral Crédito Privado/ }).click()
  const fund = page.getByRole('complementary', { name: 'Litoral Crédito Privado' }).or(page.getByRole('dialog', { name: 'Litoral Crédito Privado' }))
  await expect(fund.getByText('publicada na CVM')).toBeVisible()
  await expect(fund.getByText('00.000.000/0001-01')).toBeVisible()
  await expect(fund.getByText('R$ 116,42')).toBeVisible()
  await page.keyboard.press('Escape')

  await list.getByRole('button', { name: /^ITUB4/ }).click()
  await expect(page.getByRole('link', { name: 'Ver a página de ITUB4' })).toHaveAttribute('href', '/ativo/b3/ITUB4')
  await expect(page.getByRole('link', { name: 'Lançar compra ou venda' })).toHaveAttribute('href', /lancar\?market=b3&symbol=ITUB4/)
})

test('uma parte que falha não derruba as outras, e tentar de novo a traz', async ({ page, api }) => {
  withHoldings(api)
  api.answers[`GET ${PORTFOLIO}/funds`] = reply(500, 'erro')
  await signedIn(page)
  await page.goto('/carteira')
  await expect(page.getByText('R$ 74.623,31').first()).toBeVisible()
  await expect(page.getByText('O total não conta com os seus fundos, que não carregaram agora.')).toBeVisible()
  api.answers[`GET ${PORTFOLIO}/funds`] = funds
  await page.getByRole('button', { name: 'Tentar de novo: Fundos' }).click()
  await expect(page.getByText('R$ 86.370,14').first()).toBeVisible()
  await expect(page.getByText(/O total não conta/)).toHaveCount(0)

  // Antes da migration (503), não há o que tentar.
  api.answers[`GET ${PAPERS}`] = reply(503, { detail: 'Ainda não.' })
  await page.evaluate(() => Object.keys(localStorage).filter(key => key.startsWith('ic:copy')).forEach(key => localStorage.removeItem(key)))
  await page.reload()
  await expect(page.getByText('A renda fixa ainda não está disponível.')).toBeVisible()
  await expect(page.getByRole('button', { name: /Tentar de novo/ })).toHaveCount(0)
  await expect(page.getByRole('button', { name: /^ITUB4/ })).toBeVisible()
})

test('só a bolsa fora do ar: renda fixa e fundos continuam', async ({ page, api }) => {
  withHoldings(api)
  api.answers[`GET ${PORTFOLIO}/summary`] = reply(500, 'erro')
  await signedIn(page)
  await page.goto('/carteira')
  await expect(page.getByText('R$ 45.123,70').first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Tentar de novo: Bolsa' })).toBeVisible()
})

test('tudo fora do ar, sem preço, valores ocultos e carteira vazia', async ({ page, api }) => {
  withHoldings(api)
  for (const part of ['summary', 'funds', 'fixed-income']) api.answers[`GET ${PORTFOLIO}/${part}`] = reply(500, 'erro')
  await signedIn(page)
  await page.goto('/carteira')
  await expect(page.getByRole('heading', { name: 'Não conseguimos carregar sua carteira' })).toBeVisible()
  withHoldings(api)
  api.answers[`GET ${PORTFOLIO}/summary`] = withoutPrice
  await page.getByRole('button', { name: 'Tentar de novo' }).click()
  await expect(page.getByText(/BOVA11 ainda não tem preço\. Os R\$\s2\.635,60 que você aplicou estão fora do total/)).toBeVisible()
  await expect(page.getByText('fora do total', { exact: true }).filter({ visible: true })).toHaveCount(1)
  await expect(page.getByText('R$ 83.252,30').first()).toBeVisible()

  await page.getByRole('button', { name: 'Ocultar valores' }).click()
  await expect(page.locator('main')).not.toContainText(/83\.252|8\.641,77|2\.635,60|3\.812,407/)
  await expect(page.locator('main')).toContainText('× 38,42')
  await page.getByRole('button', { name: 'Ocultar valores' }).click()

  withoutPortfolio(api)
  api.answers['GET /portfolios'] = []
  await page.evaluate(() => Object.keys(localStorage).filter(key => key.startsWith('ic:copy')).forEach(key => localStorage.removeItem(key)))
  await page.goto('/carteira')
  await expect(page.locator('main').getByRole('link', { name: 'Lançar à mão' })).toBeVisible()
})

test('quem só tem renda fixa também tem carteira', async ({ page, api }) => {
  withHoldings(api)
  api.answers[`GET ${PORTFOLIO}/summary`] = empty
  api.answers[`GET ${PORTFOLIO}/funds`] = { totals: { gross: 0 }, funds: [] }
  await signedIn(page)
  await page.goto('/carteira')
  await expect(page.getByText('R$ 33.376,87').first()).toBeVisible()
  await page.getByRole('link', { name: 'Desempenho' }).click()
  await expect(page.getByText(/você não tem papéis dela agora/)).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Quanto cada tipo rendeu' })).toBeVisible()
})

test('abas dizem que medem só a bolsa; gráfico pelo teclado e em tabela', async ({ page, api }) => {
  withHoldings(api)
  await signedIn(page)
  await page.goto('/carteira?aba=desempenho')
  await expect(page.getByRole('heading', { name: /^Em \d{4}, sua bolsa rendeu mais que o Ibovespa e menos que o CDI/ })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Sua bolsa em reais, desde a compra' })).toBeVisible()
  await page.getByRole('img', { name: /Gráfico do rendimento/ }).focus()
  await page.keyboard.press('Home')
  await expect(page.locator('[aria-live="polite"]').filter({ hasText: 'Sua bolsa 0,0%' })).toBeAttached()
  await page.getByRole('button', { name: 'Ver como tabela' }).click()
  await expect(page.getByRole('region', { name: 'Rendimento em tabela' }).getByRole('row')).toHaveCount(251)

  await page.getByRole('link', { name: 'Risco' }).click()
  await expect(page.getByRole('heading', { name: /^Sua maior posição é CDB Banco Serrano, com 15,6% da carteira/ })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Risco da sua bolsa' })).toBeVisible()

  await page.getByRole('link', { name: 'Proventos' }).click()
  await expect(page.getByText(/^R\$\s35,50 antes do imposto$/).first()).toBeVisible()
  await expect(page.getByText('WEGE3')).toHaveCount(0)
  await page.getByRole('button', { name: 'Ver todos' }).click()
  await expect(page.getByText('WEGE3')).toBeVisible()
})

test('taxas: 1,1 é recusado, corrigir grava só o que mudou e "não sei" é resposta', async ({ page, api }) => {
  withHoldings(api)
  const saved: Record<string, unknown> = {}
  for (const paper of [CDB, LCI, LIG]) {
    api.answers[`PUT ${PAPERS}/${paper.id}`] = (route: Route) => {
      saved[paper.code] = route.request().postDataJSON()
      return paper
    }
  }
  await signedIn(page)
  await page.goto('/carteira/taxas')
  const lig = page.getByRole('region', { name: LIG.name })
  await lig.getByLabel('Quanto').fill('1,1')
  await page.getByRole('button', { name: 'Salvar taxas' }).click()
  await expect(lig.getByLabel('Quanto')).toBeFocused()
  await expect(lig.getByLabel('Quanto')).toHaveAccessibleDescription(/110 quer dizer 110% do CDI/)
  expect(saved).toEqual({})

  await lig.getByRole('button', { name: 'Não sei a taxa' }).click()
  await page.getByRole('region', { name: CDB.name }).getByLabel('Quanto').fill('108')
  await page.getByRole('button', { name: 'Salvar taxas' }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  expect(saved).toEqual({ [CDB.code]: { issuer: 'Banco Serrano', issued_on: null, liquidity: null, maturity_date: '2027-06-14', indexer: 'cdi', rate: 108 } })
})

test('da lista, "Informar taxa" abre só aquele papel, com o vencimento', async ({ page, api }) => {
  withHoldings(api)
  let saved: unknown
  api.answers[`PUT ${PAPERS}/${LIG.id}`] = (route: Route) => {
    saved = route.request().postDataJSON()
    return LIG
  }
  await signedIn(page)
  await page.goto('/carteira')
  await page.getByText('Informar taxa').filter({ visible: true }).click()
  await expect(page).toHaveURL(/taxas\?papel=LIG2803EXEMPLO/)
  await expect(page.getByRole('region', { name: LIG.name })).toBeVisible()
  await expect(page.getByRole('region', { name: CDB.name })).toHaveCount(0)
  await page.getByRole('combobox', { name: 'Como rende' }).click()
  await page.getByRole('option', { name: 'IPCA +' }).click()
  await page.getByLabel('Quanto').fill('6,2')
  await page.getByLabel('Vencimento').fill('2029-03-10')
  await page.getByRole('button', { name: 'Salvar', exact: true }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  expect(saved).toMatchObject({ indexer: 'ipca', rate: 6.2, maturity_date: '2029-03-10', issuer: 'Banco Serrano' })
})

test('lançar papel novo, resgate e fundo; apagar um lançamento pergunta antes', async ({ page, api }) => {
  withHoldings(api)
  const sent: Record<string, unknown>[] = []
  const keep = (json: object, status = 201) => async (route: Route) => {
    sent.push(route.request().postDataJSON())
    await reply(status, json)(route)
  }
  api.answers[`POST ${PAPERS}`] = keep(CDB)
  api.answers[`POST ${PAPERS}/${LCI.id}/movements`] = keep({})
  api.answers[`POST ${PORTFOLIO}/funds/movements`] = keep({})
  api.answers['GET /funds'] = [{ cnpj: '11222333000181', name: 'FUNDO FICTICIO FIA' }]
  await signedIn(page)

  await page.goto('/carteira/lancar')
  await page.getByRole('radio', { name: 'Renda fixa' }).click()
  await page.getByRole('button', { name: 'Salvar' }).click()
  await expect(page.getByLabel('Banco ou empresa')).toBeFocused()
  await page.getByLabel('Banco ou empresa').fill('Banco Inventado')
  await page.getByLabel('Valor aplicado').fill('1.500,00')
  await page.getByLabel(/^Quanto/).fill('102')
  await page.getByRole('button', { name: 'Salvar' }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  expect(sent[0]).toMatchObject({ kind: 'cdb', issuer: 'Banco Inventado', amount: 1500, indexer: 'cdi', rate: 102, applied_on: expect.any(String), idempotency_key: expect.any(String) })

  await page.goto(`/carteira/lancar?tipo=renda-fixa&papel=${LCI.code}`)
  await expect(page.getByRole('heading', { name: LCI.name })).toBeVisible()
  await page.getByLabel(/^Valor resgatado/).fill('4.000')
  await page.getByRole('radio', { name: 'Uma parte' }).click()
  await page.getByRole('button', { name: 'Salvar' }).click()
  await expect(page.getByLabel('Quantidade resgatada')).toBeFocused()
  await page.getByLabel('Quantidade resgatada').fill('500')
  await page.getByRole('button', { name: 'Salvar' }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  expect(sent[1]).toMatchObject({ kind: 'redemption', amount: 4000, quantity: 500 })

  await page.goto('/carteira/lancar?tipo=fundo')
  await page.getByRole('combobox', { name: 'Fundo' }).pressSequentially('ficticio')
  await page.getByRole('option', { name: /Fundo Ficticio FIA/ }).click()
  await page.getByLabel('Valor aplicado').fill('300')
  await page.getByRole('button', { name: 'Salvar' }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  expect(sent[2]).toMatchObject({ kind: 'application', amount: 300, cnpj: '11222333000181' })

  // O único lançamento do papel leva o papel junto.
  let deleted = 0
  api.answers[`DELETE ${PAPERS}/${LIG.id}`] = async (route: Route) => {
    deleted += 1
    api.answers[`GET ${PAPERS}`] = { ...fixedIncome, papers: fixedIncome.papers.filter(paper => paper.id !== LIG.id) }
    api.answers[`GET ${PAPERS}/movements`] = movements.filter(row => row.code !== LIG.code)
    await gone(route)
  }
  await page.goto(`/carteira?papel=${LIG.code}`)
  await page.getByText('Lançamentos (1)').click()
  await page.getByRole('button', { name: /^Apagar Aplicação/ }).click()
  await expect(page.getByText('É o único lançamento: LIG Banco Serrano sai da carteira.')).toBeVisible()
  expect(deleted).toBe(0)
  await page.getByRole('button', { name: 'Apagar mesmo' }).click()
  await expect(page.getByRole('button', { name: /^LIG/ })).toHaveCount(0)
  expect(deleted).toBe(1)
})

test('fundo sem resposta: o aviso abre a ficha, e a escolha liga à CVM', async ({ page, api }) => {
  withHoldings(api)
  const unknown = { ...funds.funds[0]!, cnpj: null, candidates: [{ cnpj: '00000000000101', name: 'LITORAL CREDITO PRIVADO FIF RF', fund_class: 'Renda Fixa' }] }
  api.answers[`GET ${PORTFOLIO}/funds`] = { ...funds, funds: [unknown, funds.funds[1]] }
  let answered: unknown
  api.answers[`POST ${PORTFOLIO}/funds/identify`] = (route: Route) => {
    answered = route.request().postDataJSON()
    api.answers[`GET ${PORTFOLIO}/funds`] = funds
    return { lines: 2 }
  }
  await signedIn(page)
  await page.goto('/carteira')
  await page.getByRole('button', { name: 'Responder' }).click()
  await expect(page.getByRole('heading', { name: 'Qual destes é o seu fundo?' })).toBeVisible()
  await page.getByRole('radio', { name: /Litoral Credito Privado/ }).click()
  await page.getByRole('button', { name: 'É este' }).click()
  await expect(page.getByRole('heading', { name: 'Qual destes é o seu fundo?' })).toHaveCount(0)
  expect(answered).toEqual([{ fund_name: 'Litoral Crédito Privado', cnpj: '00000000000101' }])
})

test('renomear a carteira: nome repetido é explicado, e o novo aparece no topo', async ({ page, api }) => {
  withHoldings(api)
  let tries = 0
  api.answers[`PATCH ${PORTFOLIO}`] = async (route: Route) => {
    tries += 1
    const { name } = route.request().postDataJSON() as { name: string }
    if (name === 'Viagem') return reply(409, { detail: 'Você já tem uma carteira com este nome.' })(route)
    const renamed = { id: PORTFOLIO_ID, name, kind: 'real', created_at: '2026-01-01T00:00:00Z' }
    api.answers['GET /portfolios'] = [renamed]
    await reply(200, renamed)(route)
  }
  await signedIn(page)
  await page.goto('/carteira')
  await page.getByRole('button', { name: /^Longo prazo/ }).click()
  await page.getByRole('menuitem', { name: 'Renomear' }).click()
  const field = page.getByRole('dialog').getByLabel('Nome')
  await expect(field).toHaveValue('Longo prazo')
  await field.fill('Viagem')
  await page.keyboard.press('Enter')
  await expect(page.getByText('Você já tem uma carteira com este nome.')).toBeVisible()
  await field.fill('Aposentadoria')
  await page.keyboard.press('Enter')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page.getByRole('button', { name: /^Aposentadoria/ })).toBeVisible()
  expect(tries).toBe(2)
})

test('Carteira em claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }) => {
  test.setTimeout(240_000)
  withHoldings(api)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await signedIn(page)
  const size = page.viewportSize()!
  const check = async (where: string) => {
    const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
    expect(violations.map(v => `${where} ${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
    for (const width of size.width < 768 ? [320, size.width] : [820, 1280, size.width]) {
      await page.setViewportSize({ ...size, width })
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${where} em ${width}`).toBeLessThanOrEqual(0)
    }
  }
  const PATHS = ['/carteira', '/carteira?papel=LCI2601EXEMPLO', '/carteira?papel=ITUB4', '/carteira?papel=Litoral%20Cr%C3%A9dito%20Privado', '/carteira?aba=desempenho', '/carteira?aba=proventos', '/carteira?aba=risco',
    '/carteira?aba=imposto', '/carteira/taxas', '/carteira/lancar', '/carteira/lancar?tipo=renda-fixa', '/carteira/lancar?tipo=fundo', `/carteira/lancar?tipo=renda-fixa&papel=${LCI.code}`]
  for (const theme of ['light', 'dark']) {
    api.preferences.theme = theme
    for (const path of PATHS) {
      await page.goto(path)
      await expect(page.locator('html')).toHaveClass(new RegExp(theme))
      await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
      await page.waitForTimeout(250)
      await check(`${theme} ${path}`)
    }
    withSmallHoldings(api)
    api.answers[`GET ${PORTFOLIO}/funds`] = reply(500, 'erro')
    await page.goto('/carteira')
    await expect(page.getByRole('button', { name: /Tentar de novo/ })).toBeVisible()
    await check(`${theme} pequena com falha`)
    withHoldings(api)
  }
})
