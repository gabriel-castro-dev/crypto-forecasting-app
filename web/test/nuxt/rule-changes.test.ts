import { mountSuspended } from '@nuxt/test-utils/runtime'
import { expect, it, vi } from 'vitest'
import MudancasPage from '../../app/pages/mudancas/index.vue'

vi.mock('#build/mudancas', () => ({ ruleChanges: [] }))

it('sem aviso aprovado, /mudancas mostra a tela vazia', async () => {
  expect((await mountSuspended(MudancasPage, { global: { stubs: { NotificationsBell: true } } })).text()).toContain('Nenhuma mudança publicada')
})
