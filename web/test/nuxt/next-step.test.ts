import { mountSuspended } from '@nuxt/test-utils/runtime'
import { describe, expect, it } from 'vitest'
import { PortfolioNextStep } from '#components'
import type { OrderToAnswer } from '../../app/utils/next-step'

const order: OrderToAnswer = { id: 'abc', state: 'handed_off', needs_answer: true, side: 'buy', symbol: 'WEGE3', quantity: 50, limit_price: 46.5, confirmed_at: `${new Date().getFullYear()}-06-28T15:00:00Z` }

describe('próximo passo de ordem', () => {
  it('ordem preparada: "Já executei" abre a execução', async () => {
    const step = await mountSuspended(PortfolioNextStep, { props: { step: { kind: 'order', order } } })
    expect(step.text().replaceAll('\u00a0', ' ')).toContain('Compra de 50 WEGE3 por até R$ 46,50, preparada em 28/06.')
    expect(step.findAll('a').map(link => [link.text(), link.attributes('href')])).toEqual([['Já executei', '/ordens/abc?executei=1'], ['Ver ordem', '/ordens/abc']])
  })
  it('ordem vencida pergunta e aceita "Não executei"', async () => {
    const step = await mountSuspended(PortfolioNextStep, { props: { step: { kind: 'expired-order', order } } })
    expect(step.text()).toContain('Esta ordem venceu. Você chegou a executar?')
    expect(step.find('button').text()).toBe('Não executei')
  })
})
