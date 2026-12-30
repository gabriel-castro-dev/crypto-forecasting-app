import AxeBuilder from '@axe-core/playwright'
import type { Page, Route } from '@playwright/test'
import { NOTICES_PORT } from '../../playwright.config'
import { NOTICES } from '../../app/amostra/dados'
import { expect, reply, signedIn, test, type FakeApi } from './fixtures'

/** Componentes comuns da v5 na página de amostra, que só existe no site de teste. */
test.use({ baseURL: `http://localhost:${NOTICES_PORT}` })

const isMobile = (page: Page) => (page.viewportSize()?.width ?? 0) < 768

async function openSamples(page: Page, api: FakeApi, theme = 'light') {
  api.preferences.theme = theme
  api.answers['GET /portfolios'] = [{ id: 'p1', name: 'Longo prazo', kind: 'real', created_at: '2026-01-01T00:00:00Z' }]
  api.answers['GET /portfolios/p1/summary'] = { positions: [] }
  api.answers['GET /notifications'] = {
    items: NOTICES.filter(notice => notice.kind !== 'rule_change'), unread_count: 3, omitted_count: 0, read_rule_changes: [], see_now: ['ordem', 'prazo'],
  }
  await page.clock.setFixedTime(new Date('2026-12-30T17:05:00Z'))
  await page.emulateMedia({ colorScheme: theme as 'light' | 'dark', reducedMotion: 'reduce' })
  await signedIn(page)
  await page.goto('/amostra')
  await expect(page.getByRole('button', { name: /^Longo prazo/ })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Avisos, 3 novos' })).toBeVisible()
}

async function expectAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(violations.map(v => `${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  expect(overflow).toBeLessThanOrEqual(0)
}

for (const theme of ['light', 'dark']) {
  test(`componentes sem falha de acesso, ${theme}`, async ({ page, api }) => {
    await openSamples(page, api, theme)
    await expectAccessible(page)
    await page.getByRole('button', { name: /^LCI/ }).click()
    await expect(page.getByRole('heading', { name: 'LCI', exact: true, level: 2 }).last()).toBeVisible()
    await expectAccessible(page)
    await page.keyboard.press('Escape')
    await page.getByRole('button', { name: 'Avisos, 3 novos' }).click()
    await expect(page.getByRole('heading', { name: 'Avisos', exact: true })).toBeVisible()
    await expectAccessible(page)
  })
}

test('sino: três grupos, marca como lido e abre o jornal em outra aba', async ({ page, api }) => {
  const read: string[][] = []
  await openSamples(page, api)
  api.answers['POST /notifications/read'] = async (route: Route) => {
    read.push((route.request().postDataJSON() as { keys: string[] }).keys)
    await reply(200, {})(route)
  }
  await page.getByRole('button', { name: 'Avisos, 3 novos' }).click()
  const panel = page.getByRole('dialog', { name: 'Avisos' })
  await expect(panel.getByRole('list', { name: 'Para ver agora' }).getByRole('listitem')).toHaveCount(2)
  await expect(panel.getByRole('list', { name: 'Novidades da sua carteira' }).getByRole('listitem')).toHaveCount(2)
  const story = panel.getByRole('link', { name: /Petróleo cai/ })
  await expect(story).toContainText(/Diário do Mercado\s*, abre em outra aba/)
  await expect(story).toHaveAttribute('rel', 'noopener noreferrer')
  await expect(story).toHaveAttribute('target', '_blank')

  await panel.getByRole('button', { name: 'Marcar todos como lidos' }).click()
  await expect(panel.getByText('Não lido:')).toHaveCount(0)
  await expect.poll(() => read).toEqual([['ordem', 'prazo', 'provento']])
  await page.keyboard.press('Escape')
  await expect(page.getByRole('button', { name: 'Avisos', exact: true })).toBeVisible()
})

test('sino sem a tabela criada: sem contador, e a tela segue', async ({ page, api }) => {
  await signedIn(page)
  api.answers['GET /notifications'] = reply(503, { detail: 'Avisos ainda não disponíveis.' })
  await page.goto('/amostra')
  await page.getByRole('button', { name: 'Avisos', exact: true }).click()
  await expect(page.getByText('Avisos ainda não disponíveis.')).toBeVisible()
})

test('bloco filtra a lista; a ficha abre pelo teclado, e Esc devolve o foco', async ({ page, api }) => {
  await openSamples(page, api)
  const stocks = page.getByRole('button', { name: /^Ações/ })
  await stocks.click()
  await expect(stocks).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('button', { name: /^CDB/ })).toHaveCount(0)
  await stocks.click()
  await expect(page.getByRole('button', { name: /^CDB/ })).toBeVisible()

  const row = page.getByRole('button', { name: /^WEGE3/ })
  await row.focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole(isMobile(page) ? 'dialog' : 'complementary', { name: 'WEGE3' })).toBeVisible()
  await expect(page.locator('[aria-current="true"]')).toContainText('WEGE3')
  await page.keyboard.press('Escape')
  await expect(row).toBeFocused()
})

test('valores ocultos somem dos blocos, da lista e das barras', async ({ page, api }) => {
  await page.addInitScript(() => localStorage.setItem('ic:hide-values', 'true'))
  await openSamples(page, api)
  await expect(page.getByText('86.370,14')).toHaveCount(0)
  await expect(page.getByText('33.376,87')).toHaveCount(0)
  await expect(page.getByText('Valores ocultos.').first()).toBeVisible()
})
