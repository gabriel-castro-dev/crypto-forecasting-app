import AxeBuilder from '@axe-core/playwright'
import { expect, test } from './fixtures'

test('privacidade e termos abrem sem conta, a partir do login', async ({ page }) => {
  await page.goto('/login')
  await page.getByRole('link', { name: 'Privacidade' }).click()
  await expect(page).toHaveURL(/\/privacidade$/)
  await expect(page.getByRole('heading', { level: 1, name: 'Privacidade' })).toBeVisible()
  await page.getByRole('link', { name: 'Termos de uso' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Termos de uso' })).toBeVisible()
})

test('abertos direto pelo endereço, em claro e escuro, sem falha de acesso', async ({ page }) => {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const path of ['/privacidade', '/termos']) {
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      await expect(page).toHaveURL(new RegExp(`${path}$`))
      expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa']).analyze()).violations).toEqual([])
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    }
  }
})
