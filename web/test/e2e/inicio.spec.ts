import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import type { Wealth } from '../../app/types/portfolio'
import { expect, reply, signedIn, test, type FakeApi } from './fixtures'
import { emptyWealth, fullBell, HOME_NOW, ORDER_ID, smallBell, smallWealth, wealth, withHome } from './home-data'
import { PORTFOLIO, summary } from './portfolio-data'

const isMobile = (page: Page) => (page.viewportSize()?.width ?? 0) < 768
const heading = (page: Page, name: string | RegExp) => page.getByRole('heading', { name })

async function open(page: Page, api: FakeApi, theme = 'light') {
  api.preferences.theme = theme
  await page.clock.setFixedTime(HOME_NOW)
  await page.emulateMedia({ colorScheme: theme as 'light' | 'dark', reducedMotion: 'reduce' })
  await signedIn(page)
  await page.goto('/')
}

async function check(page: Page, name: string) {
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
  await page.evaluate(() => document.fonts.ready)
  // E2E_SHOTS guarda as telas para comparar com docs/design/mockups/v5/final.
  if (process.env.E2E_SHOTS) {
    // Janela da altura da página, em vez de `fullPage`: a troca de tamanho na hora da foto pega o texto grande no meio.
    const before = page.viewportSize()!
    await page.setViewportSize({ ...before, height: await page.evaluate(() => document.documentElement.scrollHeight) })
    await page.waitForTimeout(200)
    await page.screenshot({ path: `${process.env.E2E_SHOTS}/${name}-${before.width}.png` })
    await page.setViewportSize(before)
  }
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(violations.map(v => `${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
  const size = page.viewportSize()!
  for (const width of isMobile(page) ? [320, size.width] : [820, 1120, size.width]) {
    await page.setViewportSize({ ...size, width })
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${name} em ${width}`).toBeLessThanOrEqual(0)
  }
}

for (const theme of ['light', 'dark']) {
  test(`completo, ${theme}: a ordem do desenho e os números da API`, async ({ page, api }) => {
    withHome(api)
    await open(page, api, theme)
    await expect(page.getByText('R$ 86.370,14', { exact: true })).toBeVisible()
    await expect(page.getByText('+R$ 106,48 no último pregão')).toBeVisible()
    await expect(page.getByText('ITUB4 puxou para cima; PETR4 e WEGE3 seguraram.')).toBeAttached()
    await expect(page.getByText(isMobile(page) ? 'Bolsa no fechamento de 29/12. Resto: 28 e 29/12.' : 'Bolsa no fechamento de ontem, 29/12. Renda fixa e fundos: valores de 28 e 29/12.')).toBeVisible()
    await expect(page.getByText('R$ 844 a mais, antes do imposto', { exact: false })).toBeVisible()
    await expect(page.getByText(/Em 1 mês, até 01\/02, de R\$\s84,2 mil a R\$\s89,3 mil\. Cobre 86% da carteira; os fundos não têm projeção/)).toBeVisible()
    await expect(page.getByRole('main').getByRole('heading', { level: 2 })).toHaveText(['Para ver agora', 'Quanto rendeu em cada mês', '2026 em uma conta', 'Para onde pode ir em 3 meses', 'Vai cair na conta', 'O que mexeu no último pregão'])
    await expect(page.getByRole('region', { name: 'Vai cair na conta' }).getByRole('listitem')).toHaveCount(4)
    await expect(page.getByRole('region', { name: 'O que mexeu no último pregão' }).getByRole('listitem')).toHaveCount(isMobile(page) ? 5 : 6)
    await check(page, `inicio-${theme}`)
  })
}

test('abre com poucas chamadas, cada rota uma vez', async ({ page, api }) => {
  withHome(api)
  const calls: string[] = []
  page.on('request', (request) => {
    const url = new URL(request.url())
    if (url.port === '8000' && request.method() === 'GET') calls.push(url.pathname.replace('/api/v1', '').replace(PORTFOLIO, ''))
  })
  await open(page, api)
  await expect(page.getByText('R$ 86.370,14', { exact: true })).toBeVisible()
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
  await expect.poll(() => calls).toContain('/quotes')
  expect(calls.filter(path => !['/preferences', '/health'].includes(path)).sort()).toEqual(['/market/indexes', '/notifications', '/portfolios', '/quotes', '/summary', '/wealth'])
})

test('gráfico pelo teclado, com balão, leitor de tela e tabela', async ({ page, api }) => {
  withHome(api)
  await open(page, api)
  const chart = page.getByRole('img', { name: /^Valor da carteira de/ })
  await expect(chart).toHaveAccessibleName(/até hoje, R\$\s86\.370, e faixa provável em 3 meses, até 05\/04: de R\$\s82,5 mil a R\$\s92,4 mil/)
  await chart.focus()
  await page.keyboard.press('End')
  const spoken = page.locator('[aria-live="polite"]')
  await expect(spoken.filter({ hasText: 'Em 3 meses, 05/04: Se subir, R$ 92,4 mil (+7,0%)' })).toBeAttached()
  await page.keyboard.press('ArrowLeft')
  await expect(spoken.filter({ hasText: 'Em 1 mês' })).toBeAttached()
  await page.keyboard.press('ArrowLeft')
  await expect(spoken.filter({ hasText: 'Hoje: O que você tem, R$ 86.370,14; O que você colocou, R$ 76.500,00' })).toBeAttached()
  if (process.env.E2E_SHOTS) await chart.screenshot({ path: `${process.env.E2E_SHOTS}/balao-${page.viewportSize()!.width}.png` })
  await page.keyboard.press('Escape')
  await expect(spoken.filter({ hasText: 'Hoje' })).toHaveCount(0)

  await page.getByRole('button', { name: 'Ver como tabela' }).click()
  await expect(page.getByRole('table', { name: 'Valor da carteira no fim de cada mês' }).getByRole('row')).toHaveCount(isMobile(page) ? 7 : 13)
  await expect(page.getByRole('table', { name: /Faixa provável/ }).getByRole('row')).toHaveCount(3)
  await check(page, 'inicio-tabela')
})

test('carteira pequena: vencimentos sobem, barras crescem e o começo é dito', async ({ page, api }) => {
  withHome(api, smallWealth, smallBell)
  await open(page, api)
  await expect(page.getByText('Só BOVA11 tem preço de bolsa.')).toBeAttached()
  await expect(heading(page, /O que mexeu/)).toHaveCount(0)
  if (!isMobile(page)) await expect(page.getByText('Sua carteira começou em março.')).toBeVisible()
  await expect(page.getByText('em 31/12/2025')).toHaveCount(0)
  await expect(page.getByText('de proventos, já na sua conta')).toHaveCount(0)
  await expect(page.getByText('R$ 13.869')).toBeVisible()
  await expect(page.getByRole('listitem').filter({ hasText: 'CDB Vale Verde' }).filter({ hasText: 'vencimento' })).toContainText('vale R$ 900 hoje')
  await expect(page.getByRole('link', { name: 'Informar taxas' })).toHaveAttribute('href', '/carteira/taxas')
  await expect(page.getByRole('link', { name: 'Ver a LCI' })).toHaveAttribute('href', '/carteira?papel=LCI-1')
  const [upcoming, year] = await Promise.all([heading(page, 'Vai cair na conta').boundingBox(), heading(page, '2026 em uma conta').boundingBox()])
  expect(upcoming!.y < year!.y).toBe(!isMobile(page))
  await check(page, 'inicio-pequena')
})

test('sem projeção: conta como chegou até aqui e diz o motivo', async ({ page, api }) => {
  withHome(api, { ...smallWealth, projections: [] }, smallBell)
  await open(page, api)
  await expect(heading(page, 'Como sua carteira chegou até aqui')).toBeVisible()
  await expect(page.getByText('nenhum papel da carteira tem histórico suficiente', { exact: false })).toBeVisible()
  await expect(page.getByText('Faixa provável')).toHaveCount(0)
  await expect(page.getByText('Se subir')).toHaveCount(0)
  await check(page, 'inicio-sem-projecao')
})

test('quase tudo em renda fixa: o pior caso provável ainda é ganho, e o texto não chama de queda', async ({ page, api }) => {
  const projections = smallWealth.projections.map(one => ({ ...one, whole: { lower: 13338, middle: 13560, upper: 13780, lower_pct: 0.3, middle_pct: 2, upper_pct: 3.6 } }))
  withHome(api, { ...smallWealth, projections }, smallBell)
  await open(page, api)
  await expect(page.getByText('No pior caso provável').last()).toBeVisible()
  await expect(page.getByText('o valor pode sair da área e cair', { exact: false })).toBeVisible()
  await expect(page.getByText('Se cair')).toHaveCount(0)
  await check(page, 'inicio-pior-caso-positivo')
})

test('só bolsa: o meio da faixa é igual a hoje', async ({ page, api }) => {
  withHome(api, { ...wealth, projections: wealth.projections.map(one => ({ ...one, whole: { lower: 76351, middle: 86370, upper: 99757, lower_pct: -11.6, middle_pct: 0, upper_pct: 15.5 } })) } satisfies Wealth)
  await open(page, api)
  await expect(page.getByText(isMobile(page) ? 'igual a hoje' : 'No meio, igual a hoje')).toBeVisible()
  await expect(page.getByText('0,0%')).toHaveCount(0)
  await check(page, 'inicio-meio-zero')
})

test('primeiro mês: só o sol e a faixa', async ({ page, api }) => {
  const months = smallWealth.months.map((month, i) => (i < 11 ? { exists: false as const, month: month.month, until: month.until } : month))
  withHome(api, { ...smallWealth, started_on: '2026-12-02', months } satisfies Wealth, smallBell)
  await open(page, api)
  await expect(page.getByRole('img', { name: /^Valor da carteira hoje, R\$\s13\.298, e faixa/ })).toBeVisible()
  await check(page, 'inicio-primeiro-mes')
})

test('sem carteira: o convite no lugar de tudo', async ({ page, api }) => {
  withHome(api, emptyWealth, { ...fullBell, items: [], see_now: [], unread_count: 0 })
  api.answers['GET /portfolios'] = []
  await open(page, api)
  await expect(heading(page, 'Veja tudo o que você investiu em um lugar só')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Avisos' })).toHaveCount(0)
  await expect(page.getByRole('link', { name: 'Ver o mercado' })).toHaveAttribute('href', '/descobrir')
  await check(page, 'inicio-sem-carteira')
  await page.getByRole('link', { name: 'Enviar arquivos' }).click()
  await expect(page).toHaveURL(/\/carteira\/importar$/)
})

test('carregando mostra o formato final; com cópia, abre com os últimos valores e troca sozinho', async ({ page, api }) => {
  withHome(api)
  let wake = () => {}
  const sleep = () => {
    const awake = new Promise<void>((resolve) => {
      wake = resolve
    })
    api.answers['GET /portfolios'] = async () => {
      await awake
      return [{ id: PORTFOLIO.split('/')[2], name: 'Longo prazo', kind: 'real', created_at: '2026-01-01T00:00:00Z' }]
    }
    api.answers['GET /notifications'] = async () => {
      await awake
      return fullBell
    }
  }
  sleep()
  await open(page, api)
  await expect(page.getByRole('status').filter({ hasText: 'Carregando sua carteira…' })).toBeAttached()
  if (process.env.E2E_SHOTS) await page.screenshot({ path: `${process.env.E2E_SHOTS}/inicio-carregando-${page.viewportSize()!.width}.png` })
  wake()
  await expect(page.getByText('R$ 86.370,14', { exact: true })).toBeVisible()
  await expect(heading(page, 'Para ver agora')).toBeVisible()

  sleep()
  api.answers[`GET ${PORTFOLIO}/wealth`] = { ...wealth, total: 90000 }
  await page.reload()
  await expect(page.getByText('R$ 86.370,14', { exact: true })).toBeVisible()
  await expect(page.getByText(/Valores de 29\/12, vistos hoje às .*Atualizando…/)).toBeVisible()
  await expect(page.getByRole('button', { name: /^Longo prazo/ })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Já executei' })).toBeVisible()
  wake()
  await expect(page.getByText('R$ 90.000,00', { exact: true })).toBeVisible()
  await expect(page.getByText('Atualizando…')).toBeHidden()
})

test('erro: diz que nada se perdeu e "Tentar de novo" abre a tela', async ({ page, api }) => {
  withHome(api)
  api.answers[`GET ${PORTFOLIO}/wealth`] = reply(500, 'erro')
  await open(page, api)
  await expect(page.getByRole('alert')).toContainText('Não conseguimos carregar sua carteira')
  await expect(page.getByRole('alert')).toContainText('Seus dados estão salvos.')
  await check(page, 'inicio-erro')
  api.answers[`GET ${PORTFOLIO}/wealth`] = wealth
  await page.getByRole('button', { name: 'Tentar de novo' }).click()
  await expect(page.getByText('R$ 86.370,14', { exact: true })).toBeVisible()
})

test('sem preço e classe indisponível são ditos ao lado do total', async ({ page, api }) => {
  withHome(api, { ...wealth, unavailable_classes: ['fund'], incomplete: [{ key: 'BOVA11', name: 'iShares Ibovespa', asset_class: 'etf', reason: 'no_price', invested: 2635.6 }] } satisfies Wealth)
  await open(page, api)
  const note = page.getByRole('note')
  await expect(note).toContainText('BOVA11 ainda não tem preço. Os R$ 2.635,60 que você aplicou estão fora do total. O preço chega na manhã depois do próximo pregão.')
  await expect(note).toContainText('O total não conta fundos: essa parte não está disponível agora.')
  await check(page, 'inicio-sem-preco')
})

test('valores ocultos: nenhum valor da pessoa fica na tela, e os gráficos falam em porcentagem', async ({ page, api }) => {
  await page.addInitScript(() => localStorage.setItem('ic:hide-values', 'true'))
  withHome(api)
  await open(page, api)
  await expect(page.getByText('Em porcentagem, porque os valores estão ocultos.', { exact: false })).toBeVisible()
  await expect(page.getByText('+2,1%', { exact: true })).toBeVisible()
  await expect(page.getByText('Os valores estão ocultos. Toque no olho', { exact: false })).toBeVisible()
  await expect(page.getByText(/Em 1 mês, até 01\/02, de −2,5% a \+3,4%/)).toBeVisible()
  const chart = page.getByRole('img', { name: /^Valor da carteira de/ })
  await chart.focus()
  await page.keyboard.press('Home')
  await page.getByRole('button', { name: 'Ver como tabela' }).click()
  // O limite da ordem é preço de mercado; nada mais pode ter R$ seguido de número.
  const text = (await page.getByRole('main').innerText()) + await chart.getAttribute('aria-label')
  expect(text.replaceAll('\u00a0', ' ').match(/R\$ \d[\d.]*,\d\d/g)).toEqual(['R$ 43,80'])
  expect(text).not.toMatch(/\d mil\b/)
  await check(page, 'inicio-oculto')
})

test('"Para ver agora": ordem leva a "Já executei", pendências da carteira completam a lista', async ({ page, api }) => {
  withHome(api, wealth, { ...fullBell, see_now: ['order_answer:WEGE3'] })
  api.answers[`GET ${PORTFOLIO}/summary`] = { ...summary, last_transaction_date: '2026-10-01', open_issues: { unrecognized: [{ source_symbol: 'ELET3', quantity: 40, first_date: '2021-03-10' }], differences: [] } }
  await open(page, api)
  const section = page.getByRole('region', { name: 'Para ver agora' })
  await expect(section.getByRole('link', { name: 'Já executei' })).toHaveAttribute('href', `/ordens/${ORDER_ID}/executada`)
  await expect(section.getByRole('link', { name: 'Ver ordem' })).toHaveAttribute('href', `/ordens/${ORDER_ID}`)
  await expect(section.getByRole('link', { name: 'Responder' })).toHaveAttribute('href', '/carteira/conferir')
  if (isMobile(page)) return expect(section.getByRole('heading', { level: 3 })).toHaveCount(2)
  await section.getByRole('button', { name: 'Não mudou' }).click()
  await expect(section.getByRole('heading', { level: 3 })).toHaveCount(2)
})

test('sem nada para ver agora, "Vai cair na conta" sobe; sem avisos, a tela segue', async ({ page, api }) => {
  withHome(api, wealth, reply(503, { detail: 'Avisos ainda não disponíveis.' }))
  await open(page, api)
  await expect(page.getByText('R$ 86.370,14', { exact: true })).toBeVisible()
  await expect(heading(page, 'Para ver agora')).toHaveCount(0)
  await expect(heading(page, 'Vai cair na conta')).toHaveCount(1)
  await expect(page.getByRole('button', { name: 'Avisos', exact: true })).toBeVisible()
  await check(page, 'inicio-sem-avisos')
})

test('sino no Início: três grupos, e o jornal abre em outra aba', async ({ page, api }) => {
  withHome(api)
  await open(page, api)
  // Cinco da API e, enquanto houver uma recente que afete a carteira, a mudança de regra aprovada.
  await page.getByRole('button', { name: /^Avisos, [56] novos$/ }).click()
  const panel = page.getByRole('dialog', { name: 'Avisos' })
  await expect(panel.getByRole('list', { name: 'Para ver agora' }).getByRole('listitem')).toHaveCount(3)
  await expect(panel.getByRole('list', { name: 'Novidades da sua carteira' })).toContainText('Você deve receber R$ 63,00 em 14/01.')
  await expect(panel.getByRole('link', { name: /Petróleo cai/ })).toHaveAttribute('target', '_blank')
  await check(page, 'inicio-sino')
})
