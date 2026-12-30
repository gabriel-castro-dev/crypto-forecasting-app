import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { NOTICES_PORT } from '../../playwright.config'
import { expect, reply, signedIn, test } from './fixtures'
import { cited, economy, holiday, news, numbers, opinions, page as newsPage, session, withMarketNews, withSmallPortfolio, withTopics } from './market-news-data'
import { PORTFOLIO, summary, withoutPortfolio } from './portfolio-data'

/** 30/12/2026, 09:00 em Brasília. */
const NOW = new Date('2026-12-30T12:00:00Z')
const isMobile = (page: Page) => (page.viewportSize()?.width ?? 0) < 768
const section = (page: Page, name: string) => page.getByRole('region', { name })
const tabs = (page: Page) => page.getByRole('navigation', { name: 'Assunto' })
/** As fotos para comparar com o desenho só saem quando `E2E_SHOTS` diz onde. */
const photo = async (page: Page, name: string) => {
  if (process.env.E2E_SHOTS) await page.screenshot({ path: `${process.env.E2E_SHOTS}/${name}-${page.viewportSize()!.width}.png`, fullPage: true })
}
const settled = async (page: Page) => {
  await expect(tabs(page)).toBeVisible()
  await expect(page.locator('main [aria-busy="true"]')).toHaveCount(0)
  await page.evaluate(() => document.fonts.ready)
}

test.beforeEach(async ({ page, api }) => {
  // A largura do desenho.
  if (process.env.E2E_SHOTS && isMobile(page)) await page.setViewportSize({ width: 390, height: 844 })
  await page.clock.setFixedTime(NOW)
  await signedIn(page)
  withMarketNews(api)
})

test('o dia, as seções e a mesma manchete uma vez só', async ({ page }) => {
  await page.goto('/noticias')
  await settled(page)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Notícias')
  const day = section(page, 'A bolsa subiu 0,21% ontem')
  await expect(day).toContainText('A sua parte na bolsa subiu 0,26%: +R$ 106,48. ITUB4 puxou para cima')
  await expect(day).toContainText('Pregão de terça, 29/12.')
  await expect(day).toContainText('144.310')
  if (isMobile(page)) {
    await expect(day.getByRole('listitem').filter({ visible: true })).toHaveText([/MGLU3/, /CSNA3/, /BRKM5/, /CVCB3/, /RENT3/, /VAMO3/])
  } else {
    await expect(day.getByRole('list', { name: 'Na bolsa' }).getByRole('listitem')).toHaveText([/MGLU3/, /CSNA3/, /BRKM5/, /COGN3/, /RAIL3/, /VAMO3/, /RENT3/, /CVCB3/])
    await expect(day.getByRole('list', { name: 'Na sua carteira' }).getByRole('listitem')).toHaveCount(6)
    await expect(day).toContainText('Magazine Luiza teve a maior alta e CVC, a maior queda.')
  }

  await expect(section(page, 'Da sua carteira').getByRole('listitem').filter({ visible: true })).toHaveCount(isMobile(page) ? 3 : 4)
  // Opinião sobre um papel da pessoa não passa por notícia dele.
  await expect(section(page, 'Da sua carteira')).not.toContainText('Corretora Horizonte')
  await expect(section(page, 'Dividendos anunciados').getByRole('listitem')).toHaveText([/KNCR11.*R\$ 63,00/, /HGLG11/, /ITUB4.*R\$ 0,1464 por ação/, /VALE3.*ter até 05\/01/, /TAEE11.*por unit/])
  const world = section(page, 'Economia e mundo')
  await expect(world.getByRole('listitem').filter({ visible: true })).toHaveCount(isMobile(page) ? 3 : 6)
  await expect(world).toContainText('Pode mexer com PETR4.')
  await expect(world).toContainText('Pode mexer com a sua renda fixa.')
  await expect(section(page, 'O que dizem os analistas')).toContainText('É a opinião deles, publicada pelos jornais. Não é recomendação do Investclaro.')
  await expect(page.getByText('Atualizado hoje, às 02:40.')).toBeVisible()
  await photo(page, 'noticias')
})

test('a matéria abre no jornal, em outra aba, e o título é só texto', async ({ page, api }) => {
  withTopics(api, { tax: [
    news('Receita explica <img src=x onerror=alert(1)>', 'Agência Litoral', '2026-12-29T12:00:00Z', { topic: 'tax' }),
    news('Endereço estranho', 'Agência Litoral', '2026-12-29T11:00:00Z', { topic: 'tax', url: 'javascript:alert(1)' }),
  ] })
  await page.goto('/noticias?assunto=regras')
  const link = page.getByRole('link', { name: /^Receita explica <img src=x onerror=alert\(1\)>, Agência Litoral, ontem, 09:00\. Abre em outra aba$/ })
  await expect(link).toHaveAttribute('target', '_blank')
  await expect(link).toHaveAttribute('rel', 'noopener noreferrer')
  await expect(page.locator('main img')).toHaveCount(0)
  await expect(page.getByText('Endereço estranho')).toBeVisible()
  await expect(page.getByRole('link', { name: /Endereço estranho/ })).toHaveCount(0)
})

test('cada assunto tem endereço próprio e funciona pelo teclado', async ({ page }) => {
  await page.goto('/noticias')
  await tabs(page).getByRole('link', { name: 'Economia e mundo' }).focus()
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/\/noticias\?assunto=economia$/)
  await expect(tabs(page).getByRole('link', { name: 'Economia e mundo' })).toHaveAttribute('aria-current', 'page')
  await expect(page.getByRole('heading', { name: /^A bolsa/ })).toHaveCount(0)
  await expect(page.getByRole('main').getByRole('listitem')).toHaveCount(economy.length)

  await page.goto('/noticias?assunto=analistas')
  await expect(page.getByRole('main').getByRole('listitem')).toHaveCount(opinions.length)
  await expect(page.getByText('Não é recomendação do Investclaro.')).toBeVisible()

  await page.goto('/noticias?assunto=carteira')
  await expect(page.getByRole('main').getByRole('listitem')).toHaveCount(cited.length - 1)
})

test('mostrar mais, de 10 em 10, com o foco na primeira nova', async ({ page, api }) => {
  const many = Array.from({ length: 13 }, (_, i) => news(`Manchete ${i + 1}`, 'Jornal', '2026-12-29T12:00:00Z', { topic: 'world' }))
  withTopics(api, { economy: many })
  await page.goto('/noticias?assunto=economia')
  await expect(page.getByRole('main').getByRole('listitem')).toHaveCount(10)
  await page.getByRole('button', { name: 'Mostrar mais notícias' }).click()
  await expect(page.getByRole('main').getByRole('listitem')).toHaveCount(13)
  await expect(page.getByRole('link', { name: /^Manchete 11,/ })).toBeFocused()
})

test('dividendos: tabela, só o que tenho e valores ocultos', async ({ page }) => {
  await page.goto('/noticias?assunto=dividendos')
  await expect(page.getByRole('heading', { name: '3 dos seus papéis anunciaram pagamento' })).toBeVisible()
  await expect(page.getByText('Você deve receber R$ 130,79 em janeiro, já sem o imposto.')).toBeVisible()
  await settled(page)
  await photo(page, 'dividendos')
  if (!isMobile(page)) {
    const row = page.getByRole('row', { name: /ITUB4/ })
    await expect(row).toContainText('JCP')
    await expect(row).toContainText('R$ 0,1775')
    await expect(row).toContainText('R$ 29,29')
    await expect(page.getByRole('row', { name: /CMIG4/ })).toContainText('Sem data')
  }
  await expect(page.getByText('VALE3').filter({ visible: true })).toBeVisible()
  await page.getByRole('radio', { name: 'Só o que tenho' }).click()
  await expect(page.getByText('VALE3').filter({ visible: true })).toHaveCount(0)
  await expect(page.getByText('KNCR11').filter({ visible: true })).toBeVisible()
  await expect(section(page, 'Nos jornais')).toContainText('Petrobras aprova R$ 1 bilhão em dividendos')

  await page.evaluate(() => localStorage.setItem('ic:hide-values', 'true'))
  await page.reload()
  await expect(page.getByText('Você deve receber')).toContainText('••••')
  await expect(page.getByText('63,00')).toHaveCount(0)
  await page.goto('/noticias')
  await expect(section(page, 'A bolsa subiu 0,21% ontem')).toContainText('A sua parte na bolsa subiu 0,26%. ITUB4')
  await expect(page.getByText('106,48')).toHaveCount(0)
})

test('carteira pequena: o que pode mexer com ela', async ({ page, api }) => {
  withSmallPortfolio(api)
  await page.goto('/noticias')
  await settled(page)
  await expect(section(page, 'A bolsa subiu 0,21% ontem')).toContainText('O seu BOVA11 foi junto: +R$ 6,83 (+0,21%).')
  const related = section(page, 'O que pode mexer com o que você tem')
  await expect(related).toContainText('Nenhuma notícia dos últimos 7 dias cita os seus papéis.')
  await expect(related.getByRole('listitem')).toHaveText([/Juros.*Pode mexer com a sua renda fixa\./, /Bolsa.*Pode mexer com BOVA11\./])
  // O que já apareceu em cima não se repete embaixo.
  await expect(section(page, 'Economia e mundo')).not.toContainText('corte de juros')
  await expect(section(page, 'Dividendos anunciados')).toContainText('Nenhum dos seus papéis anunciou nos últimos 7 dias.')
  await photo(page, 'pequena')
})

test('sem carteira: só o mercado', async ({ page, api }) => {
  withoutPortfolio(api)
  api.answers['GET /market/session'] = { ...session, numbers: { ...numbers, portfolio: null } }
  await page.goto('/noticias')
  await settled(page)
  await expect(section(page, 'A bolsa subiu 0,21% ontem')).not.toContainText(/sua parte|Na sua carteira/)
  await expect(section(page, 'Da sua carteira')).toHaveCount(0)
  await expect(section(page, 'Economia e mundo').getByRole('listitem').filter({ visible: true })).toHaveCount(isMobile(page) ? 3 : 6)
  await expect(section(page, 'Dividendos anunciados')).toContainText('VALE3')
  await photo(page, 'sem-carteira')
  await page.goto('/noticias?assunto=carteira')
  await expect(page.getByRole('heading', { name: 'Você ainda não tem carteira' })).toBeVisible()
})

test('dia sem pregão', async ({ page, api }) => {
  await page.clock.setFixedTime(new Date('2027-01-01T12:00:00Z'))
  api.answers['GET /market/session'] = holiday
  await page.goto('/noticias')
  await settled(page)
  const day = section(page, 'Hoje a bolsa não abre')
  await expect(day).toContainText('Feriado de Ano-Novo. A bolsa volta na segunda, 04/01, às 10h.')
  await expect(day).toContainText('Os números abaixo são do último pregão, quarta, 30/12. A sua parte na bolsa subiu 0,49%: +R$ 201,31.')
  await photo(page, 'sem-pregao')
})

test('noite do pregão: só manchetes, sem os números do dia anterior', async ({ page, api }) => {
  await page.clock.setFixedTime(new Date('2026-12-30T23:30:00Z'))
  api.answers['GET /market/session'] = {
    ...session, status: 'headlines_only', closed_session: '2026-12-30',
    headlines: [news('Ibovespa sobe no último pregão do ano', 'Correio Financeiro', '2026-12-30T21:40:00Z', { topic: 'market_close', label: { id: 'exchange', name: 'Bolsa' } })],
  }
  await page.goto('/noticias')
  await settled(page)
  const day = section(page, 'A bolsa já fechou hoje')
  await expect(day).toContainText('Os números entram de manhã.')
  await expect(day.getByRole('link', { name: /^Ibovespa sobe no último pregão do ano, Correio Financeiro, hoje, 18:40/ })).toBeVisible()
  await expect(day).not.toContainText('144.310')
  await expect(page.getByText('MGLU3')).toHaveCount(0)
  await photo(page, 'noite')
})

test('carregando, com o formato da tela', async ({ page, api }) => {
  let release = () => {}
  const held = new Promise<void>((resolve) => {
    release = resolve
  })
  for (const key of ['GET /market/session', 'GET /news', `GET ${PORTFOLIO}/news`, 'GET /market/payouts']) {
    const answer = api.answers[key]
    api.answers[key] = async (route, url) => {
      await held
      return typeof answer === 'function' ? answer(route, url) : answer
    }
  }
  await page.goto('/noticias')
  await expect(page.getByText('Carregando o resumo do dia…')).toBeAttached()
  await expect(page.getByText('Carregando as notícias da sua carteira…')).toBeAttached()
  await expect(tabs(page)).toBeVisible()
  await photo(page, 'carregando')
  release()
  await expect(page.getByRole('heading', { name: 'A bolsa subiu 0,21% ontem' })).toBeVisible()
})

test('falha das notícias: um aviso só, o dia e os dividendos continuam', async ({ page, api }) => {
  const working = api.answers['GET /news']
  api.answers['GET /news'] = reply(500, 'erro')
  await page.goto('/noticias')
  await expect(page.getByRole('alert')).toHaveCount(1)
  await expect(page.getByRole('alert')).toContainText('Parte das notícias não carregou')
  await expect(page.getByRole('heading', { name: 'A bolsa subiu 0,21% ontem' })).toBeVisible()
  await expect(section(page, 'Da sua carteira')).toBeVisible()
  await expect(section(page, 'Dividendos anunciados')).toContainText('KNCR11')
  await photo(page, 'erro')
  api.answers['GET /news'] = working
  await page.getByRole('button', { name: 'Tentar de novo' }).click()
  await expect(section(page, 'Economia e mundo')).toBeVisible()
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test('notícias ainda não disponíveis e pregão sem dado', async ({ page, api }) => {
  for (const key of ['GET /market/session', 'GET /news', `GET ${PORTFOLIO}/news`, 'GET /market/payouts']) api.answers[key] = reply(503, { detail: 'Ainda não disponível' })
  await page.goto('/noticias')
  await expect(page.getByRole('heading', { name: 'Notícias ainda não estão disponíveis' })).toBeVisible()
  await expect(page.getByText('Dividendos ainda não estão disponíveis.')).toBeVisible()
  await expect(page.getByRole('heading', { name: /bolsa/ })).toHaveCount(0)
  await photo(page, 'indisponivel')
})

test('nada novo e coleta parada', async ({ page, api }) => {
  withTopics(api, {}, { updated_at: '2026-12-28T23:40:00Z' })
  api.answers[`GET ${PORTFOLIO}/news`] = newsPage([])
  await page.goto('/noticias')
  await expect(page.getByText('Nenhuma notícia nova nos últimos 7 dias.')).toBeVisible()
  await expect(page.getByText('Notícias paradas desde 28/12, 20:40.')).toBeVisible()
  await photo(page, 'vazio')
  await page.goto('/noticias?assunto=analistas')
  await expect(page.getByText('Nada novo sobre este assunto nos últimos 7 dias.')).toBeVisible()
})

test('no celular, o assunto aberto fica à vista', async ({ page }) => {
  await page.goto('/noticias?assunto=regras')
  await expect(tabs(page).getByRole('link', { name: 'Regras e impostos' })).toBeInViewport({ ratio: 1 })
})

test('no menu: Notícias no lugar de Mudanças; no celular, Perfil no topo do Início', async ({ page }) => {
  await page.goto('/')
  const menu = page.getByRole('navigation', { name: 'Principal' }).filter({ visible: true })
  await expect(menu.getByRole('link')).toHaveText(['Início', 'Carteira', 'Descobrir', 'Ordens', 'Notícias'])
  if (isMobile(page)) {
    await page.getByRole('main').getByRole('link', { name: 'Perfil' }).click()
    await expect(page).toHaveURL(/\/perfil$/)
  }
  await page.goto('/mudancas')
  await expect(page).toHaveURL(/\/noticias\?assunto=regras$/)
  await expect(menu.getByRole('link', { name: 'Notícias' })).toHaveAttribute('aria-current', 'page')
})

test('Início: a linha do dia só com o pregão dos valores da tela', async ({ page, api }) => {
  const line = page.getByRole('link', { name: 'Ibovespa +0,21%, dólar −0,35%. Ver o dia' })
  const indexes = { session_date: summary.session_date, ibovespa: numbers.ibovespa, dollar: numbers.dollar }
  api.answers['GET /market/indexes'] = indexes
  await page.goto('/')
  await line.click()
  await expect(page).toHaveURL(/\/noticias$/)

  const read = page.waitForResponse(/market\/indexes/)
  api.answers['GET /market/indexes'] = { ...indexes, session_date: '2026-01-05' }
  await page.goto('/')
  await read
  await expect(page.locator('main [aria-busy="true"]')).toHaveCount(0)
  await expect(page.getByText('Ver o dia')).toHaveCount(0)
})

test('claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }) => {
  test.setTimeout(120_000)
  for (const theme of ['light', 'dark'] as const) {
    api.preferences.theme = theme
    await page.emulateMedia({ colorScheme: theme })
    for (const path of ['/noticias', ...['carteira', 'dividendos', 'economia', 'analistas', 'regras'].map(tab => `/noticias?assunto=${tab}`)]) {
      await page.goto(path)
      await expect(page.locator('html')).toHaveClass(new RegExp(theme))
      await settled(page)
      const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
      expect(violations.map(v => `${path} ${theme} ${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
      if (path === '/noticias' && theme === 'dark') await photo(page, 'escuro')
    }
  }
  const widths = isMobile(page) ? [320] : [768, 1100, 1200, 1280]
  for (const width of widths) {
    await page.setViewportSize({ width, height: 800 })
    for (const path of ['/noticias', '/noticias?assunto=dividendos']) {
      await page.goto(path)
      await settled(page)
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${path} em ${width}`).toBeLessThanOrEqual(0)
      await photo(page, path === '/noticias' ? 'largura' : 'largura-dividendos')
    }
  }
})

test.describe('com avisos fictícios', () => {
  test.use({ baseURL: `http://localhost:${NOTICES_PORT}` })
  test('regras aprovadas entram em Tudo e no assunto', async ({ page }) => {
    await page.goto('/noticias')
    await settled(page)
    const rules = section(page, 'Regras e impostos')
    await expect(rules.getByRole('listitem')).toHaveCount(2)
    await expect(rules).toContainText('Pode afetar HGLG11 e KNCR11.')
    await photo(page, 'com-regras')
    await rules.getByRole('link', { name: 'Ver todas as mudanças' }).click()
    await expect(page).toHaveURL(/assunto=regras$/)
    await expect(page.locator('main a[href^="/mudancas/"]')).toHaveCount(3)
  })
})
