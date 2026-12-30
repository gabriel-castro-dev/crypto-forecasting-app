import { mockNuxtImport, mountSuspended } from '@nuxt/test-utils/runtime'
import { describe, expect, it, vi } from 'vitest'
import { AppSidebar } from '#components'
import MudancasPage from '../../app/pages/mudancas/index.vue'

vi.mock('#build/mudancas', () => ({ ruleChanges: [] }))
// Sem Supabase no teste.
mockNuxtImport('useAccountIdentity', () => () => ({ name: computed(() => 'Marina'), email: computed(() => '') }) as ReturnType<typeof useAccountIdentity>)

describe('sem aviso aprovado', () => {
  it('o menu não tem Mudanças', async () => {
    const text = (await mountSuspended(AppSidebar)).text()
    expect(text).toContain('Descobrir')
    expect(text).not.toContain('Mudanças')
  })
  it('o endereço mostra a tela vazia', async () => {
    expect((await mountSuspended(MudancasPage)).text()).toContain('Nenhuma mudança publicada')
  })
})
