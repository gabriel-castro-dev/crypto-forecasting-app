import { resolve } from 'node:path'
import { defineNuxtModule, extendPages } from 'nuxt/kit'

/**
 * `/amostra`: todos os componentes comuns com dados inventados. Só existe em `pnpm dev` e no site
 * dos testes; o site publicado não tem a página nem o código dela.
 */
export default defineNuxtModule<{ always: boolean }>({
  meta: { name: 'amostra', configKey: 'amostra' },
  defaults: { always: false },
  setup(options, nuxt) {
    if (!nuxt.options.dev && !options.always) return
    extendPages((pages) => {
      pages.unshift({ name: 'amostra', path: '/amostra', file: resolve(nuxt.options.srcDir, 'amostra/ComponentSamples.vue') })
    })
  },
})
