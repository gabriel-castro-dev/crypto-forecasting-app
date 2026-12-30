import { resolve } from 'node:path'
import { addTemplate, defineNuxtModule } from 'nuxt/kit'
import { publishedRuleChanges, readRuleChanges } from '../config/rule-changes'

/**
 * Põe os avisos aprovados no pacote, em `#build/mudancas`. Os rascunhos são descartados aqui,
 * antes de o site ser montado: o navegador nunca os recebe.
 */
export default defineNuxtModule<{ dir: string }>({
  meta: { name: 'mudancas', configKey: 'mudancas' },
  defaults: { dir: 'app/content/mudancas' },
  setup(options, nuxt) {
    const dir = resolve(nuxt.options.rootDir, options.dir)
    nuxt.options.watch.push(dir)
    const changes = publishedRuleChanges(readRuleChanges(dir))
    addTemplate({
      filename: 'mudancas.ts',
      write: true,
      getContents: () => `import type { RuleChange } from '~/utils/rule-changes'\n\nexport const ruleChanges: RuleChange[] = ${JSON.stringify(changes, null, 2)}\n`,
    })
  },
})
