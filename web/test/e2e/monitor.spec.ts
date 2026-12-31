import type { Page } from '@playwright/test'
import { expect, signedIn, test } from './fixtures'
import { withHoldings } from './holdings-data'
import { HOME_NOW, withHome } from './home-data'
import { withMarketData } from './market-data'
import { withMarketNews } from './market-news-data'

/** Monitor de 1080p, já sem as barras do navegador. */
const MONITOR = { width: 1920, height: 950 }

const measures = (page: Page) => page.evaluate(() => {
  const box = document.querySelector('#conteudo > div')!.getBoundingClientRect()
  const side = document.querySelector('#conteudo')!.getBoundingClientRect()
  return {
    letter: getComputedStyle(document.documentElement).fontSize,
    content: Math.round(box.width),
    margin: Math.round(box.left - side.left),
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  }
})

test('monitor de 1920: o conteúdo ocupa a tela, com margem e sem rolagem lateral', async ({ page, api }, info) => {
  test.skip(info.project.name !== 'desktop')
  test.setTimeout(60_000)
  await page.clock.setFixedTime(HOME_NOW)
  await page.setViewportSize(MONITOR)
  await signedIn(page)
  const screens: [string, () => void][] = [
    ['/', () => withHome(api)],
    ['/carteira', () => withHoldings(api)],
    ['/carteira?papel=ITUB4', () => withHoldings(api)],
    ['/carteira?aba=desempenho', () => withHoldings(api)],
    ['/descobrir', () => withMarketData(api)],
    ['/ativo/b3/ITUB4', () => withMarketData(api)],
    ['/noticias', () => withMarketNews(api)],
  ]
  for (const [path, answers] of screens) {
    answers()
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 1 })).toBeAttached()
    await expect(page.locator('main [aria-busy="true"]')).toHaveCount(0)
    const { letter, content, margin, overflow } = await measures(page)
    expect({ letter, overflow }, path).toEqual({ letter: '18px', overflow: 0 })
    expect(content, path).toBeGreaterThanOrEqual(1600)
    expect(content, path).toBeLessThanOrEqual(1680)
    expect(margin, path).toBeGreaterThanOrEqual(60)
    expect(margin, path).toBeLessThanOrEqual(90)
  }

  // O gráfico acompanha a escala quando a janela muda de tamanho com a tela aberta.
  withHome(api)
  await page.goto('/')
  const chart = page.locator('svg.ic-chart')
  const fills = () => chart.evaluate(svg => Math.round(svg.getBoundingClientRect().width - svg.parentElement!.getBoundingClientRect().width))
  await expect(chart).toBeVisible()
  await expect.poll(fills).toBe(0)
  await page.setViewportSize({ width: 1699, height: 900 })
  await expect.poll(fills).toBe(0)
  expect(await measures(page)).toMatchObject({ letter: '16px', content: 1256, overflow: 0 })
})
