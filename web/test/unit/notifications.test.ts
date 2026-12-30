import { describe, expect, it } from 'vitest'
import { withRuleChange, type Notifications } from '../../app/utils/notifications'
import type { RuleChange } from '../../app/utils/rule-changes'

const now = new Date('2026-12-30T12:00:00Z')
const change: RuleChange = {
  id: '2027-01-regra', title: 'Fundos pagam mais', topic: 'bolsa', effective_date: '2027-01-01', published_on: '2026-12-30', checked_on: '2026-12-30',
  what_changes: 'Muda.', who: 'Quem investe.', when: 'Em 2027.', what_to_do: 'Nada.',
  affects: { asset_classes: ['fii'], crypto_mode: false },
  sources: [{ label: 'Lei', url: 'https://www.planalto.gov.br/lei' }],
}
const notice = (key: string, importance: 'high' | 'low') => ({
  key, importance, kind: 'order_answer' as const, date: '2026-12-29', label: 'Ordens', title: key, detail: [], target: { screen: 'orders' as const }, is_read: false,
})
const bell = (read: string[] = []): Notifications => ({
  items: [notice('a', 'high'), notice('b', 'low')], see_now: ['a'], unread_count: 2, omitted_count: 0, read_rule_changes: read,
})
const fii = [{ symbol: 'KNCR11', asset_class: 'fii' as const }]

describe('mudança de regra no sino', () => {
  it('entra depois do que pede resposta, com a chave que a API aceita', () => {
    const { items, unread } = withRuleChange(bell(), [change], fii, now)
    expect(items.map(item => item.kind)).toEqual(['order_answer', 'rule_change', 'order_answer'])
    expect(items[1]).toMatchObject({ key: 'rule_change:2027-01-regra@2026-12-30', event_date: '2027-01-01', label: 'Regra', is_read: false, detail: ['Vai valer em 01/01/2027. Pode afetar KNCR11.'] })
    expect(items[1]!.key).toMatch(/^[a-z_]{1,40}:[a-z0-9@-]{1,120}$/)
    expect(unread).toBe(3)
  })

  it('lida, continua na lista sem contar; a não lida passa na frente', () => {
    const read = bell(['rule_change:2027-01-regra@2026-12-30'])
    expect(withRuleChange(read, [change], fii, now)).toMatchObject({ unread: 2, items: [{}, { is_read: true }, {}] })
    const other = { ...change, id: '2027-02-outra', effective_date: '2027-02-01' }
    expect(withRuleChange(read, [change, other], fii, now).items[1]).toMatchObject({ target: { id: '2027-02-outra' }, is_read: false })
  })

  it('sem ativo que ela possa afetar, nada muda', () => {
    expect(withRuleChange(bell(), [change], [], now)).toEqual({ items: bell().items, unread: 2 })
  })
})
