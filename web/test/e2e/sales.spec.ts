import AxeBuilder from '@axe-core/playwright'
import { expect, reply, signedIn, test } from './fixtures'
import { PORTFOLIO, summary, withoutPortfolio, withPortfolio } from './portfolio-data'
import { monthKey, quietSales, reminder, salesAbove } from './sales-data'

const SALES = `GET ${PORTFOLIO}/sales-tax`
const YEAR = monthKey(0).slice(0, 4)
const withDeadline = { ...summary, has_sales: true, open_issues: { ...summary.open_issues, sales_deadline: { month: reminder.month, deadline: reminder.deadline } } }

test('do Início ao mês com prazo aberto, sem nunca mostrar imposto a pagar', async ({ page, api }) => {
  withPortfolio(api)
  api.answers[`GET ${PORTFOLIO}/summary`] = withDeadline
  api.answers[SALES] = salesAbove
  await signedIn(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /^Suas vendas de .* tiveram ganho$/ })).toBeVisible()
  await page.getByRole('link', { name: 'Ver vendas' }).click()
  // A ordem dos parâmetros não importa.
  await expect(page).toHaveURL(url => url.pathname === '/carteira'
    && url.searchParams.get('mes') === reminder.month
    && url.searchParams.get('aba') === 'imposto')

  await expect(page.getByRole('heading', { name: /teve ganho acima do limite$/ })).toBeVisible()
  await expect(page.getByRole('link', { name: /Abrir o ReVar/ })).toHaveAttribute('href', /^https:\/\/www\.gov\.br\/receitafederal\//)
  await expect(page.getByText(/Você vendeu R\$\s24\.300,00 em ações em/)).toBeVisible()
  await expect(page.getByText('Acima do limite', { exact: true })).toBeVisible()
  await expect(page.getByText('Conta parcial')).toBeVisible()
  await expect(page.getByText('Não é o valor do imposto')).toBeVisible()
  await expect(page.getByText('Se o ETF for de renda fixa, a regra é outra.')).toBeVisible()
  await expect(page.getByText('As outras estão no total vendido, mas não no resultado.')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Lançar a compra' })).toHaveAttribute('href', '/carteira/lancar?market=b3&symbol=MGLU3')
  await expect(page.locator('main')).not.toContainText(/você deve|a pagar:|ainda pode|falta(m)? R\$/i)

  // "Já resolvi" esconde aqui e no Início, sem trocar o mês.
  await page.getByRole('button', { name: 'Já resolvi' }).click()
  await expect(page.getByRole('link', { name: /Abrir o ReVar/ })).toBeHidden()
  await expect(page.getByRole('link', { name: /Conhecer o ReVar/ })).toBeVisible()
  await expect(page.getByText(/Você vendeu R\$\s24\.300,00/)).toBeVisible()
  await page.goto('/')
  await expect(page.getByText('R$ 38.886,90')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Ver vendas' })).toHaveCount(0)
})

test('pela Carteira: mês atual, setas pelo teclado, lista de meses e valores ocultos', async ({ page, api }) => {
  withPortfolio(api)
  api.answers[`GET ${PORTFOLIO}/summary`] = { ...summary, has_sales: true }
  api.answers[SALES] = quietSales
  await signedIn(page)
  await page.goto('/carteira')
  await page.getByRole('link', { name: 'Vendas e imposto', exact: true }).click()

  await expect(page.getByText(/Você vendeu R\$\s4\.210,00 em ações até agora, em/)).toBeVisible()
  await expect(page.getByText('Dentro do limite', { exact: true })).toBeVisible()
  const next = page.getByRole('button', { name: 'Próximo mês' })
  await expect(next).toHaveAttribute('aria-disabled', 'true')
  await page.getByRole('button', { name: 'Mês anterior' }).focus()
  await page.keyboard.press('Enter')
  await expect(page.getByText(/Você vendeu R\$\s1\.706,00 em ações/)).toBeVisible()
  await expect(page).toHaveURL(new RegExp(`mes=${monthKey(-1)}`))

  await page.getByRole('button', { name: /FIIs: R\$\s3\.166,00/ }).click()
  await expect(page.getByText(/Você vendeu R\$\s3\.166,00 em FIIs/)).toBeVisible()
  await expect(page.locator('h2:focus')).toBeVisible()
  await expect(page.getByRole('img', { name: /limite da regra/ })).toHaveCount(0)

  await next.click()
  await next.click()
  await expect(page.getByRole('img', { name: /limite da regra/ })).toBeVisible()
  await page.evaluate(() => localStorage.setItem('ic:hide-values', 'true'))
  await page.reload()
  await expect(page.getByText('Dentro do limite', { exact: true })).toBeVisible()
  await expect(page.locator('main')).not.toContainText('4.210,00')
  await expect(page.getByRole('img', { name: /limite da regra/ })).toHaveCount(0)
})

test('lembrete de dezembro abre no ano passado', async ({ page, api }) => {
  withPortfolio(api)
  const last = String(Number(YEAR) - 1)
  const due = { ...reminder, month: `${last}-12` }
  const [, above] = salesAbove.months
  api.answers[SALES] = (_route: unknown, url: URL) => (url.searchParams.get('year') === last
    ? { ...salesAbove, year: Number(last), reminder: due, months: [{ ...above, month: `${last}-12` }], years_with_sales: [Number(last)] }
    : { ...salesAbove, year: Number(YEAR), reminder: due, months: [{ ...quietSales.months[2], month: `${YEAR}-01` }], years_with_sales: [Number(last)] })
  await signedIn(page)
  await page.goto('/carteira/imposto')
  await expect(page.getByRole('heading', { name: `Dezembro de ${last}`, exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Próximo mês' }).click()
  await expect(page.getByRole('heading', { name: `Janeiro de ${YEAR}`, exact: true })).toBeVisible()
})

test('sem carteira, sem venda, indisponível e erro', async ({ page, api }) => {
  withoutPortfolio(api)
  await signedIn(page)
  await page.goto('/carteira/imposto')
  await expect(page.getByRole('heading', { name: /Veja tudo o que você investiu/ })).toBeVisible()

  withPortfolio(api)
  api.answers[SALES] = { ...quietSales, months: [], years_with_sales: [] }
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Você ainda não lançou nenhuma venda.' })).toBeVisible()

  api.answers[SALES] = reply(503, { detail: 'Ainda não.' })
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Vendas e imposto ainda não estão disponíveis' })).toBeVisible()

  api.answers[SALES] = reply(500, 'erro')
  await page.reload()
  await expect(page.getByText('Não conseguimos carregar suas vendas')).toBeVisible()
  api.answers[SALES] = quietSales
  await page.getByRole('button', { name: 'Tentar de novo' }).click()
  await expect(page.getByText(/Você vendeu R\$\s4\.210,00/)).toBeVisible()
})

test('lançar uma venda oferece as vendas do mês', async ({ page, api }) => {
  withPortfolio(api)
  api.answers[SALES] = quietSales
  api.answers['GET /assets/b3/ITUB4'] = { market: 'b3', symbol: 'ITUB4', name: 'Itaú Unibanco', asset_class: 'stock', currency: 'BRL', forecast_enabled: true }
  api.answers[`POST ${PORTFOLIO}/transactions`] = reply(201, {})
  await signedIn(page)
  await page.goto('/carteira/lancar?market=b3&symbol=ITUB4')
  await page.getByRole('radio', { name: 'Venda' }).click()
  await page.getByLabel('Quantidade').fill('10')
  await page.getByLabel('Preço por unidade').fill('38,42')
  await page.getByRole('button', { name: 'Salvar', exact: true }).click()
  await page.getByRole('link', { name: 'Ver vendas do mês' }).or(page.getByRole('button', { name: 'Ver vendas do mês' })).click()
  await expect(page).toHaveURL(new RegExp(`/carteira\\?aba=imposto&mes=${monthKey(0)}$`))
})

test('vendas em claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }, info) => {
  test.setTimeout(120_000)
  withPortfolio(api)
  api.answers[`GET ${PORTFOLIO}/summary`] = withDeadline
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await signedIn(page)
  const size = page.viewportSize()!
  for (const theme of ['light', 'dark']) {
    api.preferences.theme = theme
    for (const [name, path, sales] of [['vendas', '/carteira/imposto', quietSales], ['acima', '/carteira/imposto', salesAbove], ['posicoes', '/carteira', quietSales], ['inicio', '/', quietSales]] as const) {
      api.answers[SALES] = sales
      await page.setViewportSize(size)
      await page.goto(path)
      await expect(page.locator('html')).toHaveClass(new RegExp(theme))
      await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
      if (path === '/carteira/imposto') await expect(page.getByRole('heading', { name: 'Prejuízo a compensar' })).toBeVisible()
      const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
      expect(violations.map(v => `${theme} ${name} ${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
      if (process.env.E2E_SHOTS) await page.screenshot({ path: `${process.env.E2E_SHOTS}/${name}-${info.project.name}-${theme}.png`, fullPage: true })
      for (const width of size.width < 768 ? [320, size.width] : [820, size.width]) {
        await page.setViewportSize({ ...size, width })
        expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${name} em ${width}`).toBeLessThanOrEqual(0)
      }
    }
  }
})
