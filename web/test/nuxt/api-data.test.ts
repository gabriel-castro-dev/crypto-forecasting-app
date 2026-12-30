import { mockNuxtImport, mountSuspended } from '@nuxt/test-utils/runtime'
import { flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { DataDate, DataState } from '#components'
import { networkError } from '../../app/utils/api-errors'

const account = vi.hoisted(() => ({ id: 'ana' as string | null }))
mockNuxtImport('useAccount', () => () => ({
  id: {
    get value() {
      return account.id
    },
  },
  email: { value: null },
}))

interface Summary { total: number }

/** Tela mínima, do jeito que Início e Carteira vão usar. */
function screen(key: string, load: () => Promise<Summary>) {
  return defineComponent({
    setup() {
      const source = useApiData<Summary>(key, load, { copy: () => '2026-12-28' })
      return () => [
        h(DataDate, { source, tradeDate: '2026-12-29' }),
        h(DataState<Summary>, { source, loadingLabel: 'Carregando…', errorTitle: 'Falhou', unavailableTitle: 'Ainda não' }, {
          default: ({ data }: { data: Summary }) => `total ${data.total}`,
        }),
      ]
    },
  })
}

const save = (sub: string, key: string, total: number) => localStorage.setItem(`ic:copy:v1:${sub}:${key}`, JSON.stringify({ data: { total }, dataDate: '2026-12-28', seenAt: new Date().toISOString() }))

describe('useApiData com cópia no aparelho', () => {
  beforeEach(() => {
    localStorage.clear()
    account.id = 'ana'
  })

  it('abre com a cópia, avisa que está atualizando e troca sozinho', async () => {
    save('ana', 'a', 1)
    let answer = (_: Summary) => {}
    const wrapper = await mountSuspended(screen('a', () => new Promise((resolve) => {
      answer = resolve
    })))
    expect(wrapper.text()).toContain('total 1')
    expect(wrapper.text()).toContain('Valores de 28/12')
    expect(wrapper.text()).toContain('Atualizando…')
    expect(useCopiesOnScreen().value).toBe(1)

    answer({ total: 2 })
    await flushPromises()
    expect(wrapper.text()).toContain('total 2')
    expect(wrapper.text()).toContain('Preços do fechamento de')
    expect(JSON.parse(localStorage.getItem('ic:copy:v1:ana:a')!).data).toEqual({ total: 2 })
    expect(useCopiesOnScreen().value).toBe(0)
    wrapper.unmount()
  })

  it('falhou: a cópia continua, com "Tentar de novo"', async () => {
    save('ana', 'b', 1)
    const wrapper = await mountSuspended(screen('b', () => Promise.reject(networkError())))
    await flushPromises()
    expect(wrapper.text()).toContain('total 1')
    expect(wrapper.text()).toContain('Não conseguimos atualizar.')
    wrapper.unmount()
    expect(useCopiesOnScreen().value).toBe(0)
  })

  it('não abre a cópia de outra pessoa', async () => {
    save('bia', 'c', 9)
    const wrapper = await mountSuspended(screen('c', () => Promise.reject(networkError())))
    await flushPromises()
    expect(wrapper.text()).not.toContain('total 9')
    expect(wrapper.text()).toContain('Falhou')
    wrapper.unmount()
  })

  it('não grava se a pessoa saiu antes da resposta', async () => {
    let answer = (_: Summary) => {}
    const wrapper = await mountSuspended(screen('d', () => new Promise((resolve) => {
      answer = resolve
    })))
    account.id = null
    answer({ total: 3 })
    await flushPromises()
    expect(Object.keys(localStorage).filter(key => key.startsWith('ic:copy'))).toEqual([])
    wrapper.unmount()
  })
})
