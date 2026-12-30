import AxeBuilder from '@axe-core/playwright'
import type { Page, Route } from '@playwright/test'
import { expect, reply, signedIn, test } from './fixtures'
import { CDB, exchange, fixedIncome, funds, LCI, withHoldings } from './holdings-data'
import { day, PORTFOLIO, preview, withoutPortfolio } from './portfolio-data'

const PREVIEW = `POST ${PORTFOLIO}/imports/preview`
const SAVE = `POST ${PORTFOLIO}/imports`
const BATCH = '33333333-3333-4333-8333-333333333333'

const xlsx = (name: string) => ({ name, mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', buffer: Buffer.from('conteúdo') })
const pdf = (name: string) => ({ name, mimeType: 'application/pdf', buffer: Buffer.from('conteúdo') })
const MOVEMENTS = xlsx('movimentacao.xlsx')
const POSITION = xlsx('posicao.xlsx')
const FUNDS = pdf('extrato-fundos.pdf')

async function pick(page: Page, files: { name: string, mimeType: string, buffer: Buffer }[], button: string | RegExp = /^Escolher/) {
  const chooser = page.waitForEvent('filechooser')
  await page.getByRole('button', { name: button }).click()
  await (await chooser).setFiles(files)
}

const report = (file_name: string, report_type: string | null, over: object = {}) => ({ file_name, report_type, error: null, ignored: 0, left_out: [], rejected: [], ...over })
const nothing = { files: [], new: 0, existing: 0, unrecognized: 0, lines: [], unrecognized_symbols: [], fixed_income: null, funds: [] }
const papers = [
  { movement_date: '2025-06-14', kind: 'application', code: CDB.code, name: CDB.name, amount: 11000 },
  { movement_date: day(-342), kind: 'application', code: LCI.code, name: LCI.name, amount: 8000 },
]
const fund = (over: object = {}) => ({ fund_name: 'LITORAL CRED PRIV FIRF', cnpj: '00000000000101', candidates: [], new: 3, existing: 0, is_new_balance: true, balance_date: day(-2), gross: 6665.27, ...over })

/** Responde a prévia pelos arquivos que vieram, como a API faz, e guarda cada envio. */
function readFiles(api: { answers: Record<string, unknown> }, sent: string[], build: (names: string[]) => object) {
  api.answers[PREVIEW] = async (route: Route) => {
    const body = route.request().postDataBuffer()?.toString('utf8') ?? ''
    sent.push(body)
    await reply(200, build([...body.matchAll(/filename="([^"]+)"/g)].map(match => match[1]!)))(route)
  }
}
const typeOf = (name: string) => (name.endsWith('.pdf') ? 'funds' : name.startsWith('pos') ? 'position' : 'movements')

test('quem já tinha a bolsa envia os três arquivos e vê tudo, sem duplicar', async ({ page, api }) => {
  // A carteira de quem importou a Movimentação antes de o app ler renda fixa e fundos.
  withHoldings(api)
  api.answers[`GET ${PORTFOLIO}/fixed-income`] = { ...fixedIncome, papers: [] }
  api.answers[`GET ${PORTFOLIO}/fixed-income/movements`] = []
  api.answers[`GET ${PORTFOLIO}/funds`] = { ...funds, funds: [] }
  const reads: string[] = []
  const saves: string[] = []
  const answer = (names: string[], saved: boolean) => ({
    ...nothing,
    files: names.map(name => report(name, typeOf(name), name === MOVEMENTS.name ? { ignored: 1, left_out: [{ reason: 'Troca de corretora: a quantidade não muda', count: 1, rows: [9] }] } : {})),
    existing: 34,
    fixed_income: saved ? { new: 0, existing: 4, reported: 4, lines: [] } : { new: 4, existing: 0, reported: 4, lines: papers },
    funds: [fund(saved ? { new: 0, existing: 3, is_new_balance: false } : { cnpj: null, candidates: [{ cnpj: '00000000000101', name: 'LITORAL CREDITO PRIVADO FIF RF', fund_class: 'Renda Fixa' }, { cnpj: '00000000000282', name: 'LITORAL INFRA FIF RF' }] })],
  })
  readFiles(api, reads, names => answer(names, saves.length > 0))
  api.answers[SAVE] = async (route: Route) => {
    saves.push(route.request().postDataBuffer()?.toString('utf8') ?? '')
    api.answers[`GET ${PORTFOLIO}/fixed-income`] = fixedIncome
    api.answers[`GET ${PORTFOLIO}/funds`] = funds
    await reply(201, saves.length === 1
      ? { batch_id: BATCH, imported: 0, fixed_income_imported: 4, existing: 34, unrecognized: 0, rejected: 0, fund_movements: 3 }
      : { batch_id: null, imported: 0, fixed_income_imported: 0, existing: 41, unrecognized: 0, rejected: 0, fund_movements: 0 })(route)
  }

  await signedIn(page)
  await page.goto('/carteira')
  await expect(page.getByText('R$ 41.246,44').first()).toBeVisible()
  await page.goto('/carteira/importar')
  await expect(page.getByRole('heading', { name: 'Onde baixar cada um' })).toBeVisible()
  await expect(page.getByText('Ir para posição')).toBeVisible()
  await pick(page, [MOVEMENTS, POSITION, FUNDS])

  // Com os três, a conferência abre sozinha: a bolsa não entra de novo.
  await expect(page.getByRole('heading', { name: 'Conferir antes de salvar' })).toBeFocused()
  const box = page.getByRole('complementary').filter({ hasText: 'O que entra na carteira' })
  await expect(box.getByText('Tudo já estava na carteira')).toBeVisible()
  await expect(box.getByText('4 lançamentos novos e valor de 4 papéis')).toBeVisible()
  await expect(box.getByText('1 fundo, 3 movimentos novos')).toBeVisible()
  await expect(box.getByText('34 lançamentos já estavam na carteira e não serão repetidos.')).toBeVisible()
  await box.getByText('1 linha ficou de fora').click()
  await expect(box.getByText('1 linha: Troca de corretora: a quantidade não muda.')).toBeVisible()
  await page.getByRole('radio', { name: /Litoral Credito Privado FIF RF/ }).click()
  await page.getByRole('button', { name: 'Salvar na carteira' }).click()

  // Salvou uma vez, com os três arquivos e o fundo escolhido.
  await expect(page.getByRole('heading', { name: 'Taxas que o app calculou' })).toBeVisible()
  expect(saves).toHaveLength(1)
  for (const file of [MOVEMENTS, POSITION, FUNDS]) expect(saves[0]).toContain(`filename="${file.name}"`)
  expect(saves[0]).toContain('[{"fund_name":"LITORAL CRED PRIV FIRF","cnpj":"00000000000101"}]')
  await expect(page.getByText('7 lançamentos importados.')).toBeVisible()
  await expect(page.getByText('110% do CDI')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Corrigir a taxa: CDB Banco Serrano' })).toHaveAttribute('href', /taxas\?papel=CDB1259EXEMPLO/)
  await expect(page.getByRole('link', { name: 'Informar taxa: LIG Banco Serrano' })).toBeVisible()
  await page.getByRole('link', { name: 'Ver carteira' }).click()
  await expect(page.getByText('R$ 86.370,14').first()).toBeVisible()
  await expect(page.getByRole('button', { name: /^ITUB4/ })).toHaveCount(1)

  // De novo os mesmos arquivos: nada entra duas vezes.
  await page.goto('/carteira/importar')
  await pick(page, [MOVEMENTS, POSITION, FUNDS])
  await expect(page.getByText('41 lançamentos já estavam na carteira e não serão repetidos.')).toBeVisible()
  await expect(page.getByText('1 fundo, tudo já estava na carteira')).toBeVisible()
  await page.getByRole('button', { name: 'Salvar na carteira' }).click()
  await expect(page.getByText('Guardamos os valores e os vencimentos.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Desfazer envio' })).toHaveCount(0)
})

test('um arquivo por vez: o cartão diz o que chegou, o que falta e deixa trocar', async ({ page, api }) => {
  withHoldings(api)
  const sent: string[] = []
  readFiles(api, sent, names => ({ ...nothing, existing: 3, files: names.map(name => report(name, typeOf(name))) }))
  await signedIn(page)
  await page.goto('/carteira/importar')
  await pick(page, [MOVEMENTS, { name: 'foto.png', mimeType: 'image/png', buffer: Buffer.from('x') }])
  await expect(page.getByRole('heading', { name: 'Faltam a Posição e o extrato de fundos' })).toBeVisible()
  await expect(page.getByRole('alert')).toContainText('“foto.png” não é Excel nem PDF')
  await expect(page.getByText('Enviado', { exact: true })).toHaveCount(1)
  await expect(page.getByText('Falta', { exact: true })).toHaveCount(2)

  await pick(page, [POSITION], 'Escolher mais arquivos')
  await expect(page.getByRole('heading', { name: 'Falta só o extrato de fundos' })).toBeVisible()
  expect(sent.at(-1)).toContain('filename="movimentacao.xlsx"')

  await pick(page, [xlsx('movimentacao-2025.xlsx')], 'Trocar Movimentação')
  await expect(page.getByText('movimentacao-2025.xlsx')).toBeVisible()
  await expect(page.getByText('movimentacao.xlsx', { exact: true })).toHaveCount(0)
  expect(sent.at(-1)).not.toContain('filename="movimentacao.xlsx"')

  await page.getByRole('button', { name: 'Conferir 2 arquivos' }).click()
  await expect(page.getByRole('heading', { name: 'Conferir antes de salvar' })).toBeVisible()
  await page.getByRole('button', { name: 'Trocar arquivos' }).click()
  await expect(page.getByRole('heading', { name: 'Falta só o extrato de fundos' })).toBeVisible()
})

test('primeira vez: resolve um código, salva e desfaz', async ({ page, api }) => {
  withoutPortfolio(api)
  const sent: string[] = []
  readFiles(api, sent, names => ({
    ...preview, files: names.map(name => report(name, typeOf(name))),
    ...(sent.at(-1)!.includes('AXIA3') ? { new: 35, unrecognized: 0, unrecognized_symbols: [] } : {}),
  }))
  api.answers['GET /assets'] = [{ market: 'b3', symbol: 'AXIA3', name: 'Axia Energia', asset_class: 'stock', currency: 'BRL', forecast_enabled: true }]
  await signedIn(page)
  await page.goto('/carteira/importar')
  await pick(page, [MOVEMENTS])
  await page.getByRole('button', { name: 'Conferir 1 arquivo' }).click()
  await expect(page.getByRole('heading', { name: 'Bolsa: 34 lançamentos novos' })).toBeVisible()
  await page.getByRole('combobox', { name: 'Código atual de ELET3' }).pressSequentially('axia')
  await page.getByRole('option', { name: /AXIA3/ }).click()
  await expect(page.getByRole('heading', { name: 'Bolsa: 35 lançamentos novos' })).toBeVisible()
  await expect(page.getByText('ELET3 entra como AXIA3.')).toBeVisible()

  let body = ''
  api.answers[SAVE] = async (route: Route) => {
    body = route.request().postDataBuffer()?.toString('utf8') ?? ''
    api.answers[`GET ${PORTFOLIO}/summary`] = exchange
    await reply(201, { batch_id: BATCH, imported: 35, existing: 3, unrecognized: 0, rejected: 0 })(route)
  }
  await page.getByRole('button', { name: 'Salvar na carteira' }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  await expect(page.getByRole('status').filter({ hasText: 'Carteira atualizada' })).toContainText('35 lançamentos importados. Você tem 8 papéis.')
  expect(body).toContain('"symbol":"AXIA3"')

  let undone = 0
  api.answers[`DELETE ${PORTFOLIO}/imports/${BATCH}`] = async (route: Route) => {
    undone += 1
    withoutPortfolio(api)
    await route.fulfill({ status: 204, headers: { 'access-control-allow-origin': '*' } })
  }
  await page.getByRole('button', { name: 'Desfazer envio' }).click()
  await expect(page.getByText('Envio desfeito')).toBeVisible()
  await expect(page.locator('main').getByRole('link', { name: 'Lançar à mão' })).toBeVisible()
  expect(undone).toBe(1)
})

test('deixar para depois não impede o resto; arquivo ruim e recusa dizem o motivo', async ({ page, api }) => {
  withHoldings(api)
  api.answers[PREVIEW] = { ...nothing, files: [report('nota.xlsx', null, { error: 'Não reconhecemos as colunas de "nota.xlsx".' })] }
  await signedIn(page)
  await page.goto('/carteira/importar')
  await pick(page, [xlsx('nota.xlsx')])
  await expect(page.getByRole('alert')).toContainText('Não reconhecemos as colunas')
  await expect(page.getByRole('button', { name: /^Conferir/ })).toHaveCount(0)

  api.answers[PREVIEW] = { ...preview, files: [report(MOVEMENTS.name, 'movements')] }
  await pick(page, [MOVEMENTS])
  await page.getByRole('button', { name: 'Conferir 1 arquivo' }).click()
  await page.getByRole('button', { name: 'Deixar para depois' }).click()
  await expect(page.getByText('ELET3 fica para depois.')).toBeVisible()
  let body = ''
  api.answers[SAVE] = async (route: Route) => {
    body = route.request().postDataBuffer()?.toString('utf8') ?? ''
    await reply(409, { detail: 'Sua carteira chegou ao limite de lançamentos.' })(route)
  }
  await page.getByRole('button', { name: 'Salvar na carteira' }).click()
  await expect(page.getByRole('alert')).toContainText('Sua carteira chegou ao limite de lançamentos.')
  expect(body).toContain('[{"source_symbol":"ELET3","later":true}]')
  await expect(page.getByRole('button', { name: 'Salvar na carteira' })).toBeEnabled()
})

test('linha parecida com uma ordem executada aparece logo; indisponível não culpa o arquivo', async ({ page, api }) => {
  withHoldings(api)
  const lines = preview.lines.map((line, i) => (i === 20 ? { ...line, symbol: 'BBAS3', possible_duplicate_of: '2020-12-28' } : line))
  api.answers[PREVIEW] = { ...preview, files: [report(MOVEMENTS.name, 'movements')], lines, unrecognized: 0, unrecognized_symbols: [] }
  await signedIn(page)
  await page.goto('/carteira/importar')
  await pick(page, [MOVEMENTS])
  await page.getByRole('button', { name: 'Conferir 1 arquivo' }).click()
  await expect(page.getByText(/Há linha parecida com uma ordem/)).toBeVisible()
  await expect(page.getByText('Parece a ordem que você executou em 28/12/2020.').filter({ visible: true })).toHaveCount(1)
  await expect(page.getByRole('link', { name: 'Corrigir a data dela' }).filter({ visible: true })).toHaveAttribute('href', /lancar\?market=b3&symbol=BBAS3/)

  api.answers[PREVIEW] = reply(503, { detail: 'Ainda não.' })
  await page.goto('/carteira/importar')
  await pick(page, [MOVEMENTS])
  await expect(page.getByRole('alert')).toContainText('O envio ainda não está disponível')
  await expect(page.getByRole('alert')).toContainText('O problema não é o seu arquivo.')
})

test('envio em claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }, info) => {
  test.setTimeout(120_000)
  withHoldings(api)
  readFiles(api, [], names => ({
    ...preview, files: names.map(name => report(name, typeOf(name), { rejected: [{ row: 18, reason: 'OIBR3: "Cisão" ainda não é calculado pelo app' }] })),
    fixed_income: { new: 2, existing: 0, reported: 2, lines: papers },
    funds: [fund({ cnpj: null, candidates: [{ cnpj: '00000000000101', name: 'LITORAL CREDITO PRIVADO FIF RF', fund_class: 'Renda Fixa' }, { cnpj: '00000000000282', name: 'LITORAL INFRA FIF RF' }] })],
  }))
  api.answers[SAVE] = reply(201, { batch_id: BATCH, imported: 34, fixed_income_imported: 2, existing: 0, unrecognized: 0, rejected: 0, fund_movements: 3 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await signedIn(page)
  const size = page.viewportSize()!
  for (const theme of ['light', 'dark']) {
    const check = async (where: string) => {
      const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
      expect(violations.map(v => `${theme} ${where} ${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
      if (process.env.E2E_SHOTS) await page.screenshot({ path: `${process.env.E2E_SHOTS}/${where}-${info.project.name}-${theme}.png`, fullPage: true })
      for (const width of size.width < 768 ? [320, size.width] : [820, size.width]) {
        await page.setViewportSize({ ...size, width })
        expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${where} em ${width}`).toBeLessThanOrEqual(0)
      }
    }
    api.preferences.theme = theme
    await page.goto('/carteira/importar')
    await expect(page.locator('html')).toHaveClass(new RegExp(theme))
    await check('envio')
    await pick(page, [MOVEMENTS, POSITION])
    await expect(page.getByRole('heading', { name: 'Falta só o extrato de fundos' })).toBeVisible()
    await check('envio-parte')
    await pick(page, [FUNDS])
    await expect(page.getByRole('heading', { name: 'Qual destes é o seu fundo?' })).toBeVisible()
    await page.getByRole('radio').first().click()
    await check('conferir')
    await page.getByRole('button', { name: 'Salvar na carteira' }).click()
    await expect(page.getByRole('heading', { name: 'Taxas que o app calculou' })).toBeVisible()
    await check('salvo')
  }
})
