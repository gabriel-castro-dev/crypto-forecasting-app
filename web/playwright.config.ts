import { defineConfig, devices } from '@playwright/test'

/** E2E_PORT evita testar, por engano, o site de outra cópia do repositório aberta na mesma porta. */
const PORT = Number(process.env.E2E_PORT ?? 4173)
/** Mesmo site, montado com os avisos fictícios de `test/e2e/mudancas`. */
export const NOTICES_PORT = PORT + 1

const env = {
  NUXT_PUBLIC_SUPABASE_URL: 'https://example.supabase.co',
  NUXT_PUBLIC_SUPABASE_KEY: 'sb_publishable_ci_placeholder',
  NUXT_PUBLIC_API_BASE: 'http://localhost:8000',
}

/** Um depois do outro: o Playwright só sobe o segundo quando o primeiro responde. */
function site(port: number, dir: string, build: string) {
  const serve = `sirv ${dir} --single --quiet --port ${port}`
  return {
    command: process.env.E2E_SKIP_BUILD ? serve : `${build} && ${serve}`,
    url: `http://localhost:${port}`,
    timeout: 300_000,
    reuseExistingServer: !process.env.CI,
    env,
  }
}

/**
 * Ponta a ponta sobre o site estático, com Supabase e API simulados no navegador
 * (test/e2e/fixtures.ts). E2E_SKIP_BUILD usa os sites já gerados.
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
  webServer: [
    site(PORT, '.output/public', 'nuxt generate'),
    site(NOTICES_PORT, '.cache/avisos-ficticios/public', 'nuxt generate --envName avisos-ficticios'),
  ],
})
