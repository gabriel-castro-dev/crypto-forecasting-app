import { mockNuxtImport, mountSuspended } from '@nuxt/test-utils/runtime'
import { expect, it, vi } from 'vitest'
import { ref } from 'vue'
import NewsRulesTab from '../../app/components/news/NewsRulesTab.vue'
import type { NewsContext } from '../../app/composables/useMarketNews'

vi.mock('#build/mudancas', () => ({ ruleChanges: [] }))
mockNuxtImport('useApi', () => () => ({ get: async () => ({ items: [], sources: [], updated_at: null, next_before: null }) }))

it('sem aviso aprovado, Regras e impostos diz que não há mudança publicada', async () => {
  const context = { positions: ref([]), classes: ref(new Map()), effects: ref(new Map()), loading: ref(false) } as unknown as NewsContext
  const tab = await mountSuspended(NewsRulesTab, { props: { context }, global: { stubs: { NewsTopicList: true } } })
  expect(tab.text()).toContain('Nenhuma mudança publicada')
})
