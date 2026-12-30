import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { expect, reply, signedIn, test } from './fixtures'
import { forecast, NOW, SCORECARD, withMarketData } from './market-data'

test.beforeEach(async ({ page, api }) => {
  withMarketData(api)
  await page.clock.setFixedTime(NOW)
  await signedIn(page)
})

async function expectAccessible(page: Page) {
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(violations.map(v => `${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  expect(overflow).toBeLessThanOrEqual(0)
}

test('Descobrir: mercado lembrado, filtros no endereço e abrir um ativo', async ({ page }) => {
  await page.goto('/descobrir')
  await expect(page.getByText('20 de 30 ativos')).toBeVisible()
  await page.getByRole('button', { name: 'Mostrar mais' }).click()
  await expect(page.getByText('30 de 30 ativos')).toBeVisible()

  await page.getByRole('radio', { name: 'FIIs' }).click()
  await expect(page.getByText('1 de 1 ativos')).toBeVisible()
  await page.getByRole('combobox', { name: 'Mostrar' }).click()
  await page.getByRole('option', { name: 'Maiores altas' }).click()
  await expect(page).toHaveURL(/tipo=fiis&lista=altas/)

  await page.getByRole('radio', { name: 'Cripto' }).click()
  await expect(page).toHaveURL(/mercado=crypto/)
  await expect(page.getByRole('radio', { name: 'FIIs' })).toBeHidden()
  // Outra visita, sem nada no endereço.
  await page.goto('/descobrir')
  await expect(page.getByRole('radio', { name: 'Cripto' })).toBeChecked()

  await page.getByRole('link', { name: /ETH/ }).filter({ visible: true }).click()
  await expect(page).toHaveURL(/\/ativo\/crypto\/ETHUSDT$/)
  await expect(page.getByText('US$ 2.964,18')).toBeVisible()
  await expect(page.getByText('no último dia fechado')).toBeVisible()
})

test('Descobrir: busca nos dois mercados e sem resultado', async ({ page }) => {
  await page.goto('/descobrir?q=petr')
  await expect(page.getByRole('link', { name: /PETR4/ })).toBeVisible()
  const search = page.getByRole('searchbox', { name: 'Buscar ativo por nome ou código' })
  await search.fill('petrobas')
  await expect(page.getByRole('heading', { name: 'Nada encontrado para “petrobas”' })).toBeVisible()
  await page.getByRole('button', { name: 'Limpar busca' }).last().click()
  await expect(search).toBeFocused()
  await expect(page.getByText('20 de 30 ativos')).toBeVisible()
})

test('Descobrir sem as listas: a busca e alguns ativos continuam', async ({ page, api }) => {
  api.answers['GET /assets/lists'] = reply(503, { detail: 'Listas ainda não disponíveis.' })
  await page.goto('/descobrir')
  await expect(page.getByRole('heading', { name: 'As listas ainda não estão prontas' })).toBeVisible()
  await expect(page.getByRole('combobox', { name: 'Mostrar' })).toHaveCount(0)
  await expectAccessible(page)
  await page.getByRole('main').getByRole('link', { name: /PETR4/ }).click()
  await expect(page).toHaveURL(/\/ativo\/b3\/PETR4$/)
})

test('Ativo: o prazo muda a frase, o acerto e o gráfico', async ({ page, api }) => {
  api.answers['GET /assets/b3/ITUB4/forecast'] = forecast(false)
  await page.goto('/ativo/b3/ITUB4')
  await expect(page.getByText('Daqui a 1 mês, o preço deve estar entre R$ 35,90 e R$ 41,20')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Nesse prazo, acertamos 77 de 100 vezes' })).toBeVisible()

  await page.getByRole('radio', { name: '3 meses' }).click()
  await expect(page.getByText('Daqui a 3 meses, o preço deve estar entre R$ 33,60 e R$ 44,10')).toBeVisible()
  await expect(page.getByText('Ainda há poucas faixas encerradas')).toBeVisible()
  const chart = page.getByRole('group', { name: /Faixa provável em 3 meses, de R\$\s33,60/ })
  await expect(chart).toBeVisible()

  // Só teclado: último preço, depois a faixa.
  await chart.focus()
  await page.keyboard.press('ArrowLeft')
  await expect(chart.locator('[aria-live]')).toHaveText(/^29\/12: Preço R\$\s38,42$/)
  await page.keyboard.press('End')
  await expect(chart.locator('[aria-live]')).toHaveText(/Faixa provável, próx. 3 meses: De R\$\s33,60, Até R\$\s44,10/)

  // Carteira, proventos e, sem a rota de ordens, nenhum botão que leve a lugar nenhum.
  await expect(page.getByText('200 ações')).toBeVisible()
  await expect(page.getByText('R$ 0,1775 antes do imposto').filter({ visible: true })).toBeVisible()
  await page.getByRole('link', { name: 'Ver o placar' }).click()
  await expect(page.getByRole('heading', { name: 'A faixa provável acertou 78 de cada 100 vezes' })).toBeVisible()
  await page.getByRole('link', { name: /ITUB4/ }).filter({ visible: true }).first().click()
  await expect(page).toHaveURL(/\/ativo\/b3\/ITUB4$/)
})

test('Ativo: modo avançado grava na conta e a tabela tem os mesmos dados', async ({ page, api }) => {
  await page.goto('/ativo/b3/ITUB4')
  await expect(page.getByRole('heading', { name: 'Faixa histórica' })).toBeVisible()
  await page.getByRole('switch', { name: 'Modo avançado' }).click()
  await expect(page.getByRole('heading', { name: 'Indicadores' })).toBeVisible()
  await expect.poll(() => api.saved.at(-1)).toMatchObject({ advanced_mode: true, phone: '+5511912345678' })
  await expect(page.getByText('Cada vela é uma semana.')).toBeVisible()

  await page.getByRole('button', { name: 'Escolher o que aparece no gráfico' }).click()
  await page.getByRole('switch', { name: 'Média 200' }).click()
  await page.keyboard.press('Escape')
  await page.getByRole('button', { name: 'Ver como tabela' }).click()
  await expect(page.getByRole('columnheader', { name: 'Média 200' })).toBeVisible()
  await expect(page.getByRole('cell', { name: 'Faixa histórica, 1 mês' })).toBeVisible()
})

test('tabela que ainda não existe não derruba o resto da página', async ({ page, api }) => {
  for (const route of ['/assets/b3/ITUB4/forecast', '/assets/b3/ITUB4/signals', '/assets/b3/ITUB4/events', '/portfolios', '/forecasts/scorecard']) {
    api.answers[`GET ${route}`] = reply(503, { detail: 'Dados ainda não disponíveis.' })
  }
  await page.goto('/ativo/b3/ITUB4')
  await expect(page.getByRole('heading', { name: 'A faixa de preço ainda não está disponível' })).toBeVisible()
  await expect(page.getByRole('heading', { name: /Proventos|Na sua carteira|não estão disponíveis/i })).toHaveCount(0)
  await expect(page.getByText('R$ 38,42', { exact: true })).toBeVisible()
  await expect(page.getByRole('group', { name: /^ITUB4: preço de/ })).toBeVisible()
  await page.goto('/placar')
  await expect(page.getByRole('heading', { name: 'O placar ainda não está disponível' })).toBeVisible()
})

test('Placar sem faixa encerrada diz quando sai o primeiro resultado', async ({ page, api }) => {
  api.answers['GET /forecasts/scorecard'] = { ...SCORECARD, hits: 0, total: 0, sessions: 0, is_conclusive: false, from: null, to: null, horizons: [], latest: [] }
  await page.goto('/placar')
  await expect(page.getByRole('heading', { name: 'Ainda não há resultado para mostrar' })).toBeVisible()
  await expect(page.getByText('5 pregões depois')).toBeVisible()
  await expectAccessible(page)
})

test('claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }, info) => {
  test.setTimeout(120_000)
  if (info.project.name === 'celular') await page.setViewportSize({ width: 320, height: 700 })
  for (const theme of ['light', 'dark']) {
    api.preferences.theme = theme
    for (const advanced of [false, true]) {
      api.preferences.advanced_mode = advanced
      for (const path of ['/ativo/b3/ITUB4', '/ativo/crypto/ETHUSDT', ...(advanced ? [] : ['/descobrir', '/descobrir?mercado=crypto', '/placar'])]) {
        await page.goto(path)
        await expect(page.locator('html')).toHaveClass(new RegExp(theme))
        await expectAccessible(page)
      }
    }
  }
})
