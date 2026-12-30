import { defineConfig, devices } from '@playwright/test'

const PORT = 4173
const serve = `sirv .output/public --single --quiet --port ${PORT}`

/**
 * Ponta a ponta sobre o site estático, com Supabase e API simulados no navegador
 * (test/e2e/fixtures.ts). E2E_SKIP_BUILD usa o `.output/public` que já existe.
 */
export default defineConfig({
  testDir: './test/e2e',
  outputDir: './test-results',
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: 2,
  reporter: 'list',
  use: {
    baseURL: `http://localhost:${PORT}`,
    locale: 'pt-BR',
    timezoneId: 'America/Sao_Paulo',
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } },
    { name: 'celular', use: { ...devices['Desktop Chrome'], viewport: { width: 360, height: 740 }, hasTouch: true } },
  ],
  webServer: {
    command: process.env.E2E_SKIP_BUILD ? serve : `nuxt generate && ${serve}`,
    url: `http://localhost:${PORT}`,
    timeout: 300_000,
    reuseExistingServer: !process.env.CI,
    env: {
      NUXT_PUBLIC_SUPABASE_URL: 'https://example.supabase.co',
      NUXT_PUBLIC_SUPABASE_KEY: 'sb_publishable_ci_placeholder',
      NUXT_PUBLIC_API_BASE: 'http://localhost:8000',
    },
  },
})
