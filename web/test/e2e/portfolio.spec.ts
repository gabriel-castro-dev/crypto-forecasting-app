import AxeBuilder from '@axe-core/playwright'
import type { Page, Route } from '@playwright/test'
import { expect, reply, signedIn, test, USER } from './fixtures'
import { day, empty, income, PORTFOLIO, preview, summary, withoutPortfolio, withPortfolio } from './portfolio-data'

const xlsx = (name: string) => ({ name, mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', buffer: Buffer.from('conteúdo') })
const difference = { symbol: 'ITUB4', name: 'Itaú Unibanco', computed_quantity: 180, reported_quantity: 200, reported_date: day(-1) }
const withIssues = (unrecognized: object[], differences: object[]) => ({ ...summary, open_issues: { unrecognized, differences } })

async function pickFiles(page: Page, files: { name: string, mimeType: string, buffer: Buffer }[]) {
  const chooser = page.waitForEvent('filechooser')
  await page.getByRole('button', { name: 'Escolher arquivos' }).click()
  await (await chooser).setFiles(files)
}

test('primeira vez: importar da B3, resolver um código e desfazer', async ({ page, api }) => {
  withoutPortfolio(api)
  const sent: string[] = []
  const answer = (json: object, status = 200) => async (route: Route) => {
    sent.push(route.request().postDataBuffer()?.toString('utf8') ?? '')
    await reply(status, json)(route)
  }
  api.answers[`POST ${PORTFOLIO}/imports/preview`] = async (route: Route) => {
    const solved = route.request().postDataBuffer()?.includes('AXIA3')
    await answer(solved ? { ...preview, new: 35, unrecognized: 0, unrecognized_symbols: [] } : preview)(route)
  }
  api.answers['GET /assets'] = [{ market: 'b3', symbol: 'AXIA3', name: 'Axia Energia', asset_class: 'stock', currency: 'BRL', forecast_enabled: true }]

  await signedIn(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /Veja todos os seus investimentos/ })).toBeVisible()
  await page.getByRole('link', { name: 'Importar da B3' }).click()

  await pickFiles(page, [xlsx('movimentacao.xlsx'), xlsx('posicao.xlsx'), { name: 'extrato.png', mimeType: 'image/png', buffer: Buffer.from('x') }])
  await expect(page.getByRole('heading', { name: '34 lançamentos novos' })).toBeFocused()
  await expect(page.getByRole('alert')).toContainText('“extrato.png” não é Excel')
  await expect(page.getByText('3 já estavam na carteira e não serão repetidos')).toBeVisible()
  expect(sent[0]).toContain('filename="posicao.xlsx"')
  expect(sent[0]).not.toContain('extrato.png')

  const code = page.getByRole('combobox', { name: 'Código atual de ELET3' })
  await code.pressSequentially('axia')
  await page.getByRole('option', { name: /AXIA3/ }).click()
  await expect(page.getByRole('heading', { name: '35 lançamentos novos' })).toBeFocused()
  await expect(page.getByText('ELET3 entra como AXIA3.')).toBeVisible()

  api.answers[`POST ${PORTFOLIO}/imports`] = answer({ batch_id: '33333333-3333-4333-8333-333333333333', imported: 35, existing: 3, unrecognized: 0, rejected: 1 }, 201)
  api.answers[`GET ${PORTFOLIO}/summary`] = summary
  await page.getByRole('button', { name: 'Importar 35' }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  await expect(page.getByRole('status').filter({ hasText: 'Carteira atualizada' })).toContainText('35 lançamentos importados. Você tem 7 ativos.')
  expect(sent.at(-1)).toContain('"symbol":"AXIA3"')

  let undone = 0
  api.answers[`DELETE ${PORTFOLIO}/imports/33333333-3333-4333-8333-333333333333`] = async (route: Route) => {
    undone += 1
    api.answers[`GET ${PORTFOLIO}/summary`] = empty
    await route.fulfill({ status: 204, headers: { 'access-control-allow-origin': '*' } })
  }
  await page.getByRole('button', { name: 'Desfazer importação' }).click()
  await expect(page.getByText('Importação desfeita')).toBeVisible()
  await expect(page.getByRole('heading', { name: /Veja todos os seus investimentos/ })).toBeVisible()
  expect(undone).toBe(1)
})

test('importar: deixar para depois não impede o resto; arquivo ruim diz o motivo', async ({ page, api }) => {
  withPortfolio(api)
  let sent = ''
  api.answers[`POST ${PORTFOLIO}/imports/preview`] = { ...preview, files: [{ file_name: 'nota.xlsx', report_type: null, error: 'Não reconhecemos as colunas de "nota.xlsx".', ignored: 0, rejected: [] }], new: 0, existing: 0, unrecognized: 0, lines: [], unrecognized_symbols: [] }
  await signedIn(page)
  await page.goto('/carteira/importar')
  await pickFiles(page, [xlsx('nota.xlsx')])
  await expect(page.getByRole('alert')).toContainText('Não reconhecemos as colunas')

  api.answers[`POST ${PORTFOLIO}/imports/preview`] = preview
  await pickFiles(page, [xlsx('movimentacao.xlsx')])
  await page.getByRole('button', { name: 'Deixar para depois' }).click()
  await expect(page.getByText('ELET3 fica para depois.')).toBeVisible()
  api.answers[`POST ${PORTFOLIO}/imports`] = async (route: Route) => {
    sent = route.request().postDataBuffer()?.toString('utf8') ?? ''
    await reply(409, { detail: 'Sua carteira chegou ao limite de lançamentos.' })(route)
  }
  await page.getByRole('button', { name: 'Importar 34' }).click()
  await expect(page.getByRole('alert')).toContainText('Sua carteira chegou ao limite de lançamentos.')
  expect(sent).toContain('[{"source_symbol":"ELET3","later":true}]')
  await expect(page.getByRole('button', { name: 'Importar 34' })).toBeEnabled()
})

test('importar: linha parecida com uma ordem executada aparece logo e diz a data', async ({ page, api }) => {
  withPortfolio(api)
  const lines = preview.lines.map((line, i) => (i === 20 ? { ...line, symbol: 'BBAS3', possible_duplicate_of: '2020-12-28' } : line))
  api.answers[`POST ${PORTFOLIO}/imports/preview`] = { ...preview, lines, unrecognized: 0, unrecognized_symbols: [] }
  await signedIn(page)
  await page.goto('/carteira/importar')
  await pickFiles(page, [xlsx('movimentacao.xlsx')])
  await expect(page.getByText(/Há linha parecida com uma ordem/)).toBeVisible()
  await expect(page.getByText('Parece a ordem que você executou em 28/12/2020.').filter({ visible: true })).toHaveCount(1)
  await expect(page.getByRole('link', { name: 'Corrigir a data dela' }).filter({ visible: true })).toHaveAttribute('href', /lancar\?market=b3&symbol=BBAS3/)
  await expect(page.getByRole('button', { name: 'Importar 34' })).toBeEnabled()
  await page.getByRole('button', { name: 'Mostrar os 34' }).click()
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(violations.map(v => v.id)).toEqual([])
})

test('importar: a renda fixa aparece na conferência, com o motivo do que ficou de fora', async ({ page, api }) => {
  withPortfolio(api)
  const line = { movement_date: '2020-12-01', kind: 'application', code: 'CDB0000TEST', name: 'CDB Banco Fictício', amount: 500 }
  api.answers[`POST ${PORTFOLIO}/imports/preview`] = {
    ...preview, new: 0, existing: 9, unrecognized: 0, lines: [], unrecognized_symbols: [],
    files: [{ file_name: 'movimentacao.xlsx', report_type: 'movements', ignored: 2, left_out: [{ reason: 'Troca de corretora: a quantidade não muda', count: 2, rows: [3, 4] }], rejected: [] }],
    fixed_income: { new: 1, existing: 0, reported: 0, lines: [line] },
  }
  await signedIn(page)
  await page.goto('/carteira/importar')
  await pickFiles(page, [xlsx('movimentacao.xlsx')])
  await expect(page.getByRole('heading', { name: '1 lançamento novo' })).toBeFocused()
  await expect(page.getByText('Aplicação · CDB Banco Fictício')).toBeVisible()
  await page.getByText('2 linhas ficaram de fora').click()
  await expect(page.getByText('2 linhas: Troca de corretora: a quantidade não muda.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Importar 1' })).toBeEnabled()
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(violations.map(v => v.id)).toEqual([])
})

test('importar: planilha e extrato de fundos entram juntos, em um envio', async ({ page, api }) => {
  withPortfolio(api)
  const line = { movement_date: '2020-12-01', kind: 'application', code: 'CDB0000TEST', name: 'CDB Banco Fictício', amount: 500 }
  const fund = { fund_name: 'FUNDO FICTICIO FIA', cnpj: '11222333000181', candidates: [], new: 2, existing: 0, is_new_balance: true, balance_date: '2020-12-29', gross: 420 }
  api.answers[`POST ${PORTFOLIO}/imports/preview`] = {
    ...preview, unrecognized: 0, unrecognized_symbols: [], fixed_income: { new: 1, existing: 0, reported: 0, lines: [line] }, funds: [fund],
  }
  let sent = 0
  api.answers[`POST ${PORTFOLIO}/imports`] = async (route: Route) => {
    sent += 1
    await reply(201, { batch_id: 'b1', imported: 34, fixed_income_imported: 1, existing: 0, unrecognized: 0, rejected: 0, fund_movements: 2 })(route)
  }
  await signedIn(page)
  await page.goto('/carteira/importar')
  await pickFiles(page, [xlsx('movimentacao.xlsx'), { ...xlsx('extrato.pdf'), mimeType: 'application/pdf' }])
  await expect(page.getByRole('heading', { name: '1 fundo no extrato' })).toBeVisible()
  await expect(page.getByRole('heading', { name: '35 lançamentos novos' })).toBeVisible()
  await expect(page.getByText('Aplicação · CDB Banco Fictício')).toBeVisible()
  await page.getByRole('button', { name: 'Importar tudo' }).click()
  await expect(page).toHaveURL(/\/carteira$/)
  expect(sent).toBe(1)
})

test('importação indisponível não culpa o arquivo', async ({ page, api }) => {
  api.answers['GET /portfolios'] = reply(503, { detail: 'Carteira ainda não disponível.' })
  await signedIn(page)
  await page.goto('/carteira/importar')
  await pickFiles(page, [xlsx('movimentacao.xlsx')])
  await expect(page.getByRole('alert')).toContainText('A importação ainda não está disponível')
  await expect(page.getByRole('alert')).toContainText('O problema não é o seu arquivo.')
})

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
  await expect(page.getByText('ITUB4').filter({ visible: true })).toBeVisible()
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

test('gráfico pelo teclado e como tabela; proventos sem data e antes do imposto', async ({ page, api }) => {
  withPortfolio(api)
  api.answers[`GET ${PORTFOLIO}/income`] = { ...income, upcoming_30d: { amount: 138.69, has_unknown_tax: true }, upcoming: [...income.upcoming, { ...income.upcoming[0], symbol: 'AAPL34', kind: 'other', gross_amount: 18.4, net_amount: null, tax_status: 'unknown' }] }
  await signedIn(page)
  await page.goto('/carteira?aba=desempenho')
  await expect(page.getByRole('heading', { name: /Em \d{4} sua carteira rendeu mais que o Ibovespa e menos que o CDI/ })).toBeVisible()
  const chart = page.getByRole('img', { name: /Gráfico do rendimento/ })
  await chart.focus()
  await page.keyboard.press('Home')
  await expect(page.locator('[aria-live="polite"]').filter({ hasText: 'Sua carteira 0,0%' })).toBeAttached()
  await page.keyboard.press('ArrowRight')
  await expect(page.locator('[aria-live="polite"]').filter({ hasText: 'CDI +0,1%' })).toBeAttached()
  await page.getByRole('button', { name: 'Ver como tabela' }).click()
  await expect(page.getByRole('region', { name: 'Rendimento em tabela' }).getByRole('row')).toHaveCount(251)

  await page.getByRole('link', { name: 'Proventos' }).click()
  await expect(page.getByText('Valor antes do imposto')).toBeVisible()
  await expect(page.getByText('Parte dos valores está antes do imposto.')).toBeVisible()
  await expect(page.getByText('Sem data')).toBeVisible()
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

test('telas da carteira em claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }) => {
  test.setTimeout(120_000)
  withPortfolio(api)
  api.answers[`GET ${PORTFOLIO}/summary`] = withIssues([], [difference])
  api.answers['GET /account'] = { email: USER.email, assets_count: 7, transactions_count: 34, orders_count: 9 }
  api.answers[`POST ${PORTFOLIO}/imports/preview`] = preview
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
    for (const path of ['/', '/carteira', '/carteira?aba=desempenho', '/carteira?aba=proventos', '/carteira?aba=risco', '/carteira/conferir', '/carteira/lancar', '/perfil/apagar', '/carteira/importar']) {
      await page.goto(path)
      await expect(page.locator('html')).toHaveClass(new RegExp(theme))
      await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
      await check(`${theme} ${path}`)
    }
    await pickFiles(page, [xlsx('movimentacao.xlsx')])
    await expect(page.getByRole('heading', { name: '34 lançamentos novos' })).toBeVisible()
    await check(`${theme} prévia`)
    await page.goto('/carteira')
    await page.getByRole('button', { name: 'Adicionar' }).click()
    await expect(page.getByRole('link', { name: /Atualizar pelo arquivo da B3/ })).toBeVisible()
    await check(`${theme} adicionar`)
  }
})
