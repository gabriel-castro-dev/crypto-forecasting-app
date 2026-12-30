import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { expect, reply, signedIn, test, USER } from './fixtures'
import { withMarketData } from './market-data'

const isMobile = (page: Page) => (page.viewportSize()?.width ?? 0) < 768
const menu = (page: Page) => page.getByRole('navigation', { name: 'Principal' })

async function expectAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(violations.map(v => `${v.id}: ${v.nodes.map(n => n.target).join(' | ')}`)).toEqual([])
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  expect(overflow).toBeLessThanOrEqual(0)
}

test('entrar, navegar pelo menu e trocar o tema', async ({ page, api }) => {
  await page.goto('/')
  await expect(page).toHaveURL(/\/login$/)

  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByLabel('E-mail')).toBeFocused()
  await expect(page.getByLabel('E-mail')).toHaveAccessibleDescription('Informe um e-mail válido.')

  await page.getByLabel('E-mail').fill(USER.email)
  await page.getByLabel('Senha', { exact: true }).fill('errada')
  await expect(page.getByText('Informe a senha.')).toBeHidden()
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('alert')).toContainText('E-mail ou senha inválidos')

  await page.getByLabel('Senha', { exact: true }).fill('certa-123')
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('heading', { name: 'Início' })).toBeAttached()

  await menu(page).getByRole('link', { name: 'Descobrir' }).click()
  await expect(page.getByRole('heading', { name: 'Descobrir', level: 1 })).toBeFocused()

  // No celular, a entrada do Perfil é um botão no topo do Início.
  if (isMobile(page)) await menu(page).getByRole('link', { name: 'Início' }).click()
  await page.getByRole('link', { name: /Perfil/ }).click()
  await page.getByRole('radio', { name: 'Escuro' }).click()
  await expect(page.locator('html')).toHaveClass(/dark/)
  await expect.poll(() => api.saved.length).toBe(1)
  // Trocar o tema não apaga o que está fora da tela.
  expect(api.saved[0]).toMatchObject({ theme: 'dark', phone: '+5511912345678', notifications: { enabled: true } })
  expect(api.saved[0]).not.toHaveProperty('email')

  // Na volta, o tema já vem na primeira pintura, antes do app montar.
  await page.route('**/_nuxt/**', route => route.abort())
  await page.reload()
  await expect(page.locator('html')).toHaveClass(/dark/)
})

test('telas em claro e escuro, sem falha de acesso nem rolagem lateral', async ({ page, api }) => {
  for (const theme of ['light', 'dark']) {
    api.preferences.theme = theme
    await page.emulateMedia({ colorScheme: theme as 'light' | 'dark' })
    for (const path of ['/login', '/signup', '/forgot-password']) {
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      await expectAccessible(page)
    }
  }
  await signedIn(page)
  for (const theme of ['light', 'dark']) {
    api.preferences.theme = theme
    for (const path of ['/perfil', '/ativo/b3/PETR4', '/nao-existe']) {
      await page.goto(path)
      await expect(page.locator('html')).toHaveClass(new RegExp(theme))
      await expect(page.locator('[aria-busy="true"]')).toHaveCount(0)
      await expectAccessible(page)
    }
  }
})

test('endereços antigos levam às telas novas', async ({ page }) => {
  await signedIn(page)
  await page.goto('/graficos?symbol=BTCUSDT&tf=1d')
  await expect(page).toHaveURL(/\/ativo\/crypto\/BTCUSDT\?tf=1d$/)
  await expect(page.getByText('US$ 98.123,40')).toBeVisible()
  await page.goto('/mercado')
  await expect(page).toHaveURL(/\/descobrir\?mercado=crypto$/)
  await page.goto('/preferencias')
  await expect(page).toHaveURL(/\/perfil$/)
})

test('gráfico troca de cor com o tema sem ser recriado', async ({ page, api }) => {
  withMarketData(api)
  await signedIn(page)
  await page.emulateMedia({ colorScheme: 'light' })
  await page.goto('/ativo/crypto/ETHUSDT')
  const canvas = page.getByRole('group', { name: /^ETH: preço de/ }).locator('canvas').first()
  await expect(canvas).toBeVisible()
  await canvas.evaluate(el => el.setAttribute('data-antes', ''))
  const light = await canvas.screenshot()

  // O tema da conta é o do sistema, que muda com a tela aberta.
  await page.emulateMedia({ colorScheme: 'dark' })
  await expect(page.locator('html')).toHaveClass(/dark/)
  await expect(canvas).toHaveAttribute('data-antes', '')
  await expect.poll(async () => (await canvas.screenshot()).equals(light)).toBe(false)
})

test('busca pelo teclado abre o ativo', async ({ page }) => {
  await signedIn(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Início' })).toBeAttached()
  if (isMobile(page)) await page.getByRole('button', { name: 'Buscar ativo' }).click()
  else await page.keyboard.press('/')

  const search = page.getByRole('combobox', { name: 'Buscar ativo' })
  await expect(search).toBeFocused()
  await search.pressSequentially('petr')
  await expect(page.getByRole('option', { name: /PETR4/ })).toBeVisible()
  await page.keyboard.press('ArrowDown')
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/\/ativo\/b3\/PETR4$/)
  await expect(page.getByText('queda de 2,14%')).toBeAttached()
})

test('endereço errado oferece a busca, e cripto aparece como moeda', async ({ page }) => {
  await signedIn(page)
  await page.goto('/nao-existe')
  await expect(page.getByRole('heading', { name: 'Não encontramos esta página', level: 1 })).toBeVisible()
  await page.getByRole('combobox', { name: 'Buscar ativo' }).fill('btc')
  const option = page.getByRole('option', { name: /BTC/ })
  await expect(option).toContainText('Bitcoin')
  await expect(option).toContainText('Cripto')
  await expect(option).not.toContainText('BTCUSDT')
  await option.click()
  await expect(page).toHaveURL(/\/ativo\/crypto\/BTCUSDT$/)
})

test('ícone da aba e prévia do link estão no HTML e os arquivos existem', async ({ request }) => {
  // Quem mostra a prévia lê só o HTML, sem rodar o site.
  const html = await (await request.get('/')).text()
  expect(html).toContain('property="og:title" content="Investclaro"')
  const image = /property="og:image" content="https:\/\/[^/"]+(\/[^"]+)"/.exec(html)?.[1]
  const icon = /rel="icon" href="([^"]+)" type="image\/svg/.exec(html)?.[1]
  expect([image, icon]).toEqual(['/brand/compartilhar.png', '/favicon.svg'])
  for (const [file, type] of [[image!, 'image/png'], [icon!, 'image/svg+xml']] as const) {
    const answer = await request.get(file)
    expect(answer.headers()['content-type']).toContain(type)
  }
})

test('API acordando avisa e abre sozinha; 503 fica só no bloco', async ({ page, api }) => {
  let wake = () => {}
  const awake = new Promise<void>((resolve) => {
    wake = resolve
  })
  // O servidor inteiro está desligado: nenhuma rota responde até ele voltar.
  await page.route('http://localhost:8000/**', async (route) => {
    await awake
    await route.fallback()
  })
  api.answers['GET /assets/b3/PETR4'] = reply(503, { detail: 'Ainda não.' })
  await signedIn(page)
  await page.goto('/ativo/b3/PETR4')
  await expect(page.getByRole('heading', { name: 'Ligando o servidor' })).toBeVisible({ timeout: 10_000 })
  wake()
  await expect(page.getByRole('heading', { name: 'Ligando o servidor' })).toBeHidden()
  await expect(page.getByRole('heading', { name: 'Os dados deste ativo ainda não estão disponíveis' })).toBeVisible()
})

test('sair apaga as cópias do aparelho', async ({ page }) => {
  await signedIn(page)
  await page.goto('/perfil')
  await expect(page.getByRole('button', { name: 'Sair' })).toBeVisible()
  await page.evaluate((id) => {
    localStorage.setItem(`ic:copy:v1:${id}:resumo`, '{}')
  }, USER.id)
  await page.getByRole('button', { name: 'Sair' }).click()
  await expect(page).toHaveURL(/\/login$/)
  expect(await page.evaluate(() => Object.keys(localStorage).filter(key => key.startsWith('ic:copy')))).toEqual([])
})
