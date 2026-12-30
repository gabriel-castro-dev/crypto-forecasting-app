import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { expect, reply, signedIn, test } from './fixtures'
import { NOW, withMarketData } from './market-data'
import { move, newsPage, withNews } from './news-data'

const why = (page: Page) => page.getByRole('region', { name: 'Por que mexeu?' })
const news = (page: Page) => page.getByRole('region', { name: /otícias e documentos$/ })

test.describe('página do ativo', () => {
  test.beforeEach(async ({ page, api }) => {
    withMarketData(api)
    await page.clock.setFixedTime(NOW)
    await signedIn(page)
  })

  test('o que saiu perto da variação e as outras notícias, de 10 em 10', async ({ page, api }) => {
    const asked: (string | null)[] = []
    withNews(api, 'b3/ITUB4', asked)
    await page.goto('/ativo/b3/ITUB4')
    await expect(why(page)).toContainText('ITUB4 subiu 1,12% em 29/12. No mesmo dia, o Ibovespa caiu 1,58%.')
    await expect(why(page)).toContainText('Isso não quer dizer que foram a causa.')
    const link = why(page).getByRole('link', { name: 'Fato relevante, documento oficial, B3, 28/12, 19:10, abre em outra aba' })
    await expect(link).toHaveAttribute('target', '_blank')
    await expect(link).toHaveAttribute('rel', 'noopener noreferrer')

    await expect(news(page).getByRole('heading')).toHaveText('Outras notícias e documentos')
    await expect(news(page).getByRole('listitem')).toHaveCount(3)
    await expect(news(page)).toContainText('CVM · 22/12')
    await expect(news(page)).not.toContainText('22/12,')
    // Manchete é texto puro, e endereço sem https não vira link.
    await expect(news(page)).toContainText('<b>conselho</b>')
    await expect(news(page).getByRole('link')).toHaveCount(2)
    await expect(news(page)).toContainText('Atualizado hoje, 07:40')

    const more = news(page).getByRole('button', { name: /Mostrar mais/ })
    await more.click()
    await expect(news(page).getByRole('listitem')).toHaveCount(13)
    await expect(news(page).getByRole('link', { name: /^Manchete antiga 1,/ })).toBeFocused()
    expect(asked).toEqual([null])
    await more.click()
    await expect(news(page).getByRole('listitem')).toHaveCount(18)
    await expect(more).toBeHidden()
    expect(asked).toEqual([null, newsPage.next_before])
  })

  test('falha ao pedir mais mantém a lista e deixa tentar de novo', async ({ page, api }) => {
    withNews(api, 'b3/ITUB4')
    await page.goto('/ativo/b3/ITUB4')
    const more = news(page).getByRole('button', { name: /Mostrar mais/ })
    await more.click()
    const working = api.answers['GET /assets/b3/ITUB4/news']
    api.answers['GET /assets/b3/ITUB4/news'] = reply(500, 'erro')
    await more.click()
    await expect(news(page).getByRole('alert')).toHaveText('Não conseguimos carregar mais. Tente de novo.')
    await expect(news(page).getByRole('listitem')).toHaveCount(17)
    api.answers['GET /assets/b3/ITUB4/news'] = working
    await more.click()
    await expect(news(page).getByRole('listitem')).toHaveCount(18)
    await expect(news(page).getByRole('alert')).toBeHidden()
  })

  test('sem texto, sem variação e indisponível', async ({ page, api }) => {
    api.answers['GET /assets/b3/ITUB4/moves'] = [{ ...move, items: [] }]
    api.answers['GET /assets/b3/ITUB4/news'] = { ...newsPage, items: [], next_before: null }
    await page.goto('/ativo/b3/ITUB4')
    await expect(why(page)).toContainText('Não encontramos notícia nem documento perto dessa data.')
    await expect(news(page)).toContainText('Nenhuma notícia encontrada nas fontes que acompanhamos: B3, InfoMoney, Valor e Agência Brasil.')

    // A variação forte é de outro pregão.
    api.answers['GET /assets/b3/ITUB4/moves'] = [{ ...move, is_latest_session: false }]
    api.answers['GET /assets/b3/ITUB4/news'] = newsPage
    await page.reload()
    await expect(news(page).getByRole('heading')).toHaveText('Notícias e documentos')
    await expect(why(page)).toBeHidden()

    for (const route of ['moves', 'news']) api.answers[`GET /assets/b3/ITUB4/${route}`] = reply(503, { detail: 'Notícias ainda não disponíveis.' })
    await page.reload()
    await expect(page.getByRole('heading', { name: 'Proventos' })).toBeVisible()
    await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
    await expect(why(page)).toBeHidden()
    await expect(news(page)).toBeHidden()
  })

  test('claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }, info) => {
    withNews(api, 'b3/ITUB4')
    if (info.project.name === 'celular') await page.setViewportSize({ width: 320, height: 700 })
    for (const theme of ['light', 'dark']) {
      api.preferences.theme = theme
      await page.goto('/ativo/b3/ITUB4')
      await expect(page.locator('html')).toHaveClass(new RegExp(theme))
      await expect(news(page)).toBeVisible()
      await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
      const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
      expect(violations.map(v => `${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0)
    }
  })
})
