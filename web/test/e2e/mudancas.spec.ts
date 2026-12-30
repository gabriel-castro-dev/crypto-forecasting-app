import { readdirSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import AxeBuilder from '@axe-core/playwright'
import type { Page, Route } from '@playwright/test'
import { NOTICES_PORT } from '../../playwright.config'
import { readRuleChanges } from '../../config/rule-changes'
import { expect, signedIn, test } from './fixtures'
import { fixedIncome, withHoldings } from './holdings-data'
import { NOW } from './orders-data'
import { PORTFOLIO, withPortfolio } from './portfolio-data'

const root = (path: string) => fileURLToPath(new URL(`../../${path}`, import.meta.url))
const isMobile = (page: Page) => (page.viewportSize()?.width ?? 0) < 768

/** Todo o texto publicado, com os códigos `\xe3` e `\u00e3` desfeitos. */
function siteText(dir: string): string {
  return readdirSync(dir, { recursive: true, encoding: 'utf8' })
    .filter(name => /\.(js|mjs|html|json|css|map|txt|webmanifest)$/.test(name))
    .map(name => readFileSync(`${dir}/${name}`, 'utf8'))
    .join('\n')
    .replace(/\\u([0-9a-f]{4})|\\x([0-9a-f]{2})/gi, (_, u, x) => String.fromCharCode(parseInt(u ?? x, 16)))
    .replaceAll('\\"', '"')
}

const SITES = [
  { name: 'o site publicado', notices: 'app/content/mudancas', dir: '.output/public' },
  { name: 'o site de teste', notices: 'test/e2e/mudancas', dir: '.cache/avisos-ficticios/public' },
]

for (const site of SITES) {
  test(`${site.name} tem os avisos aprovados e nada dos rascunhos`, () => {
    const text = siteText(root(site.dir))
    // Controle: a busca enxerga os textos das telas.
    expect(text).toContain('Nenhuma mudança publicada')
    for (const notice of readRuleChanges(root(site.notices))) {
      for (const part of [`"${notice.id}"`, notice.title, notice.what_changes]) {
        const found = text.includes(part) || text.includes(part.replaceAll('"', '`')) || text.includes(part.replaceAll('"', '\''))
        expect(found, `${notice.id}: ${part}`).toBe(notice.approved)
      }
      if (notice.review_note) expect(text.includes(notice.review_note), `${notice.id}: nota de revisão`).toBe(false)
    }
  })
}

test('site publicado: só as mudanças aprovadas aparecem em Regras e impostos', async ({ page }) => {
  const published = readRuleChanges(root('app/content/mudancas')).filter(notice => notice.approved)
  await signedIn(page)
  await page.goto('/mudancas')
  await expect(page).toHaveURL(/\/noticias\?assunto=regras$/)
  await expect(page.getByRole('heading', { name: 'Regras e impostos' })).toBeVisible()
  await expect(page.locator('main a[href^="/mudancas/"]')).toHaveCount(published.length)
  await expect(page.getByText('Nenhuma mudança publicada.')).toHaveCount(published.length ? 0 : 1)
})

test.describe('com avisos fictícios', () => {
  test.use({ baseURL: `http://localhost:${NOTICES_PORT}` })

  test('achar um aviso, ler e voltar, com a API fora do ar', async ({ page }) => {
    await page.route('http://localhost:8000/**', route => route.abort())
    await signedIn(page)
    await page.goto('/ordens')
    await page.getByRole('link', { name: 'Notícias' }).filter({ visible: true }).click()
    await page.getByRole('link', { name: 'Regras e impostos' }).click()

    const rows = page.locator('main a[href^="/mudancas/"]')
    await expect(rows).toHaveText([/títulos imaginários\s*Vai valer em 01\/01\/2099/, /ainda mais distante\s*Vai valer em 01\/06\/2099/, /1% para 2%\s*Vale desde 02\/01\/2020/])
    await rows.first().focus()
    await page.keyboard.press('Enter')

    await expect(page.getByRole('heading', { level: 1 })).toBeFocused()
    await expect(page.getByRole('heading', { level: 2 })).toHaveText(['O que muda', 'Para quem', 'A partir de quando', 'O que fazer', 'Fonte oficial'])
    await expect(page.getByText('Quem tem cotas do fundo inventado. Não sabemos quais fundos inventados têm esses títulos.')).toBeVisible()
    await expect(page.locator('strong')).toHaveText('fundo inventado')
    await expect(page.getByText('Conferido em 30/12/2026.')).toBeVisible()
    const source = page.getByRole('link', { name: /^Lei fictícia 1\/2099, art\. 1º\s+abre em outra aba$/ })
    await expect(source).toHaveAttribute('target', '_blank')
    await expect(source).toHaveAttribute('rel', /noopener/)

    await page.getByRole('link', { name: 'Voltar para Regras e impostos' }).click()
    await expect(page).toHaveURL(/\/noticias\?assunto=regras$/)
  })

  test('do Início ao aviso que pode afetar a carteira; aberto, ele sai do Início', async ({ page, api }) => {
    withPortfolio(api)
    const read: string[] = []
    api.answers['POST /notifications/read'] = (route: Route) => {
      read.push(...(route.request().postDataJSON() as { keys: string[] }).keys)
      return {}
    }
    await page.clock.setFixedTime(NOW)
    await signedIn(page)
    await page.goto('/')
    await page.getByRole('button', { name: 'Avisos, 1 novo' }).click()
    const row = page.getByRole('dialog', { name: 'Avisos' }).getByRole('link', { name: /fundos inventados/ })
    await expect(row).toContainText('Vai valer em 01/01/2099. Pode afetar HGLG11 e KNCR11.')
    await row.click()

    await expect(page.getByRole('heading', { level: 2 })).toHaveText(['Pode afetar sua carteira', 'O que muda', 'Para quem', 'A partir de quando', 'O que fazer', 'Fonte oficial'])
    await expect(page.getByText('Você tem HGLG11 e KNCR11. Não sabemos quais fundos inventados têm esses títulos.')).toBeVisible()
    await expect(page.getByText(/Não sabemos quais fundos/)).toHaveCount(1)
    const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
    expect(violations.map(v => v.id)).toEqual([])
    await page.getByRole('link', { name: 'KNCR11' }).click()
    await expect(page).toHaveURL(/\/ativo\/b3\/KNCR11$/)

    await expect(page.getByRole('button', { name: 'Avisos', exact: true })).toBeVisible()
    expect(read).toEqual([expect.stringMatching(/^rule_change:/)])
  })

  test('regra de renda fixa que ainda não começou: o título que a pessoa já tem não muda', async ({ page, api }) => {
    withHoldings(api)
    await signedIn(page)
    await page.goto('/noticias?assunto=regras')
    const row = page.locator('main a[href="/mudancas/regra-futura-distante"]')
    await expect(row).toContainText('O que você já tem não muda.')
    await row.click()
    await expect(page.getByRole('heading', { name: 'O que você já tem não muda' })).toBeVisible()
    await expect(page.getByText('LCI Banco Litoral: emitido antes desta regra. Ela vale para títulos novos.')).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Pode afetar sua carteira' })).toHaveCount(0)
  })

  test('regra de renda fixa: na lista e no detalhe, só o título do tipo afetado', async ({ page, api }) => {
    withHoldings(api)
    api.answers[`GET ${PORTFOLIO}/fixed-income`] = { ...fixedIncome, papers: fixedIncome.papers.map(paper => ({ ...paper, issued_on: '2099-07-01' })) }
    await signedIn(page)
    await page.goto('/noticias?assunto=regras')
    const row = page.locator('main a[href="/mudancas/regra-futura-distante"]')
    await expect(row).toContainText('Pode afetar LCI Banco Litoral.')
    await row.click()
    await expect(page.getByRole('heading', { name: 'Pode afetar sua carteira' })).toBeVisible()
    await expect(page.getByText('Você tem LCI Banco Litoral.')).toBeVisible()
    await expect(page.getByRole('link', { name: 'LCI Banco Litoral' })).toHaveCount(0)
  })

  test('aviso corrigido diz o que mudou; rascunho e endereço errado não abrem', async ({ page }) => {
    await signedIn(page)
    await page.goto('/mudancas/regra-vigente')
    await expect(page.getByText('Corrigido em 03/02/2020: a alíquota de teste era 2%, e não 3%.')).toBeVisible()
    for (const id of ['regra-rascunho', 'nao-existe']) {
      await page.goto(`/mudancas/${id}`)
      await expect(page.getByRole('heading', { name: 'Não encontramos este aviso' })).toBeVisible()
    }
    await page.getByRole('link', { name: 'Ver as mudanças' }).click()
    await expect(page).toHaveURL(/\/noticias\?assunto=regras$/)
  })

  test('claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }) => {
    await signedIn(page)
    for (const theme of ['light', 'dark']) {
      api.preferences.theme = theme
      await page.emulateMedia({ colorScheme: theme as 'light' | 'dark' })
      for (const path of ['/noticias?assunto=regras', '/mudancas/regra-futura', '/mudancas/regra-vigente', '/mudancas/nao-existe', '/perfil']) {
        await page.goto(path)
        await expect(page.locator('html')).toHaveClass(new RegExp(theme))
        await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
        const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
        expect(violations.map(v => `${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
      }
    }
    if (!isMobile(page)) return
    await page.setViewportSize({ width: 320, height: 640 })
    for (const path of ['/noticias?assunto=regras', '/mudancas/regra-futura']) {
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0)
    }
  })
})
