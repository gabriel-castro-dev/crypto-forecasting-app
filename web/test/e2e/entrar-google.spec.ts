import type { Page } from '@playwright/test'
import { USER, expect, fakeSession, test } from './fixtures'

/** O Google e o Supabase de mentira: a volta chega em /confirm com o que vier em `fragment`. */
async function googleReturns(page: Page, fragment: string) {
  const asked: URL[] = []
  await page.route('https://example.supabase.co/auth/v1/authorize**', (route) => {
    const url = new URL(route.request().url())
    asked.push(url)
    return route.fulfill({ status: 302, headers: { location: `${url.searchParams.get('redirect_to')}#${fragment}` } })
  })
  return asked
}

function sessionFragment() {
  const { access_token, refresh_token, expires_in, expires_at } = fakeSession()
  return new URLSearchParams({ access_token, refresh_token, expires_in: String(expires_in), expires_at: String(expires_at), token_type: 'bearer', provider_token: 'teste' }).toString()
}

test('entra pelo Google e volta para onde estava', async ({ page }) => {
  const asked = await googleReturns(page, sessionFragment())
  await page.goto('/perfil')
  await expect(page).toHaveURL(/\/login$/)
  await page.getByRole('button', { name: 'Continuar com o Google' }).click()
  await expect(page).toHaveURL(/\/perfil$/)
  expect(asked[0]?.searchParams.get('provider')).toBe('google')
  await expect(page.getByRole('textbox', { name: 'E-mail' })).toHaveValue(USER.email)
  // Ninguém confirmou e-mail nenhum aqui.
  await expect(page.getByText('E-mail confirmado.')).toHaveCount(0)
})

test('cancelar no Google volta ao login com um aviso certo', async ({ page }) => {
  await googleReturns(page, 'error=access_denied&error_description=The+user+denied+access')
  await page.goto('/signup')
  await page.getByRole('button', { name: 'Continuar com o Google' }).click()
  await expect(page).toHaveURL(/\/login\?reason=google-failed$/)
  await expect(page.getByText('Não foi possível entrar com o Google.')).toBeVisible()
  await expect(page.getByText('Este link não vale mais')).toHaveCount(0)
})

test('link de e-mail continua confirmando e avisando quando venceu', async ({ page }) => {
  await page.goto('/confirm#error=access_denied&error_code=otp_expired&error_description=expired')
  await expect(page.getByText('Este link não vale mais. Peça um novo.')).toBeVisible()
  await page.goto('about:blank')
  await page.goto(`/confirm#${sessionFragment()}&type=signup`)
  await expect(page.getByText('E-mail confirmado.').first()).toBeVisible()
})
