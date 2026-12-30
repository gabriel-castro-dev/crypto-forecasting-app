import { expect, signedIn, test } from './fixtures'
import { NOTICES_PORT } from '../../playwright.config'
import { NOTICES } from '../../app/amostra/dados'
import { withPortfolio } from './portfolio-data'

test.use({ baseURL: `http://localhost:${NOTICES_PORT}` })
const OUT = process.env.SHOTS!
for (const theme of ['light', 'dark']) for (const w of [1440, 390]) {
  test(`${theme}-${w}`, async ({ page, api }, info) => {
    test.skip(info.project.name !== 'desktop'); test.setTimeout(120000)
    withPortfolio(api)
    api.preferences.theme = theme
    const list = await api.answers['GET /portfolios'] as { name: string }[]
    list[0]!.name = 'Longo prazo'
    api.answers['GET /notifications'] = { items: NOTICES.filter(n => n.kind !== 'rule_change'), unread_count: 4, omitted_count: 0, read_rule_changes: [], see_now: ['ordem', 'prazo'] }
    await page.clock.setFixedTime(new Date('2026-12-30T17:05:00Z'))
    await page.setViewportSize({ width: w, height: 900 })
    await page.emulateMedia({ colorScheme: theme as 'light', reducedMotion: 'reduce' })
    await signedIn(page)
    const shot = async (n: string, full = true) => { await page.waitForTimeout(400); await page.screenshot({ path: `${OUT}/${n}-${theme}-${w}.png`, fullPage: full }) }
    await page.goto('/amostra'); await expect(page.getByRole('button', { name: /^Avisos, / })).toBeVisible()
    await shot('amostra')
    await page.getByRole('button', { name: /^Avisos, / }).click(); await shot('sino', false); await page.keyboard.press('Escape')
    await page.getByRole('button', { name: /^LCI/ }).click(); await shot('ficha', false); await page.keyboard.press('Escape')
    for (const [n, p] of [['inicio', '/'], ['carteira', '/carteira'], ['desempenho', '/carteira?aba=desempenho'], ['descobrir', '/descobrir'], ['perfil', '/perfil'], ['nova', '/ordens/nova'], ['importar', '/carteira/importar'], ['ativo', '/ativo/b3/PETR4']]) { await page.goto(p!); await page.waitForTimeout(900); await shot(n!) }
  })
}
