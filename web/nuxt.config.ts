import { publicSupabaseKey } from './config/supabase-key'

const DESCRIPTION = 'Copiloto de carteira para quem investe no longo prazo. Veja o que você tem, o que mudou e o que pode acontecer. Gratuito e de código aberto.'
/** Quem mostra a prévia do link só aceita imagem com endereço completo. A Vercel informa o domínio no build. */
const SITE_URL = `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL || 'crypto-forecasting-app.vercel.app'}`

// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  modules: [
    '@nuxt/eslint',
    '@nuxt/ui',
    '@nuxtjs/supabase',
    '@vueuse/nuxt',
    '@nuxt/test-utils/module',
  ],

  // Site de teste com avisos fictícios, em pastas próprias: `pnpm generate:avisos-ficticios`.
  $env: {
    'avisos-ficticios': {
      buildDir: '.nuxt/avisos-ficticios',
      mudancas: { dir: 'test/e2e/mudancas' },
      amostra: { always: true },
      nitro: { output: { dir: '.cache/avisos-ficticios' } },
    },
  },

  // SPA estático: dashboard atrás de login, API token-only (Bearer) → nada a pré-renderizar.
  // Ver docs/adr/0001-frontend-spa-static.md.
  ssr: false,

  devtools: {
    enabled: true,
  },

  app: {
    head: {
      title: 'Investclaro',
      htmlAttrs: { lang: 'pt-BR' },
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1, viewport-fit=cover' },
        { name: 'description', content: DESCRIPTION },
        { name: 'color-scheme', content: 'light dark' },
        // Prévia do link compartilhado.
        { property: 'og:type', content: 'website' },
        { property: 'og:site_name', content: 'Investclaro' },
        { property: 'og:title', content: 'Investclaro' },
        { property: 'og:description', content: DESCRIPTION },
        { property: 'og:locale', content: 'pt_BR' },
        { property: 'og:image', content: `${SITE_URL}/brand/compartilhar.png` },
        { property: 'og:image:width', content: '1200' },
        { property: 'og:image:height', content: '630' },
        { property: 'og:image:alt', content: 'Investclaro: veja o que você tem, o que mudou e o que pode acontecer.' },
        { name: 'twitter:card', content: 'summary_large_image' },
      ],
      link: [
        { rel: 'icon', href: '/favicon.svg', type: 'image/svg+xml' },
        { rel: 'icon', href: '/favicon-32.png', type: 'image/png', sizes: '32x32' },
        { rel: 'apple-touch-icon', href: '/apple-touch-icon.png' },
        { rel: 'manifest', href: '/manifest.webmanifest' },
      ],
    },
  },

  css: ['~/assets/css/main.css'],

  // O script do módulo aplica o tema salvo antes da primeira pintura.
  colorMode: {
    preference: 'system',
    fallback: 'light',
    storageKey: 'ic-theme',
  },

  runtimeConfig: {
    public: {
      // Sobrescrito por NUXT_PUBLIC_API_BASE (ver ../.env.example).
      apiBase: 'http://localhost:8000',
    },
  },

  compatibilityDate: '2026-08-19',

  typescript: {
    strict: true,
  },

  eslint: {
    config: {
      stylistic: {
        commaDangle: 'always-multiline',
        braceStyle: '1tbs',
      },
    },
  },

  // Ícones vão no pacote: sem isto, o site estático os busca em api.iconify.design a cada visita.
  icon: {
    clientBundle: {
      scan: { globInclude: ['app/**/*.{vue,ts}'], globExclude: ['node_modules', '.nuxt', '.output'] },
    },
  },

  supabase: {
    // Explícitos de propósito: sem isto o módulo cai em SUPABASE_KEY, a chave secreta do
    // servidor, que está no mesmo .env, e a publicaria no JavaScript do site.
    url: process.env.NUXT_PUBLIC_SUPABASE_URL || process.env.SUPABASE_URL || '',
    key: publicSupabaseKey(process.env),
    // SPA sem servidor: sessão em localStorage gerida pelo supabase-js (fluxo implícito);
    // nunca manipulamos tokens manualmente. Ver docs/adr/0003-auth-supabase-module-token-only.md.
    useSsrCookies: false,
    redirect: true,
    redirectOptions: {
      login: '/login',
      callback: '/confirm',
      exclude: ['/signup', '/confirm-email', '/forgot-password', '/reset-password', '/privacidade', '/termos'],
      saveRedirectToCookie: true,
    },
    // A SPA nunca consulta o Postgres diretamente (só a API REST) → sem tipos de banco.
    types: false,
  },
})
