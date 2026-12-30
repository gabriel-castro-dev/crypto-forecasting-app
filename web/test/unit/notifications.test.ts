import { describe, expect, it } from 'vitest'
import { badgeText, noticeGroups, noticeLink, noticeTile, tileDate, withRuleChange, type BellNotice, type Notice, type Notifications } from '../../app/utils/notifications'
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

describe('painel do sino', () => {
  const item = (value: Partial<BellNotice>): BellNotice => ({ ...notice('x', 'low'), ...value })

  it('separa nos três grupos; sem `see_now`, vale o que pede resposta', () => {
    const items: Notice[] = [notice('a', 'high'), notice('b', 'low'), item({ key: 'c', kind: 'news' })]
    const keys = (seeNow?: string[]) => Object.values(noticeGroups(items, seeNow)).map(group => group.map(one => one.key))
    expect(keys()).toEqual([['a'], ['b'], ['c']])
    expect(keys(['b', 'sumiu', 'a'])).toEqual([['b', 'a'], [], ['c']])
  })

  it('quadradinho: data no vencimento e na regra; senão o rótulo', () => {
    expect(noticeTile(item({ kind: 'maturity', asset_class: 'fixed_income', event_date: '2027-01-22', label: 'LCI' }))).toEqual({ assetClass: 'fixed_income', date: '2027-01-22', code: 'LCI' })
    expect(noticeTile(item({ kind: 'payout_announced', event_date: '2027-01-14', label: 'KNCR11' }))).toEqual({ assetClass: null, date: null, code: 'KNCR11' })
    const rule = withRuleChange(bell(), [change], fii, now).items[1]!
    expect(noticeTile(rule)).toEqual({ assetClass: 'fii', date: '2027-01-01', code: 'Regra' })
    expect([tileDate('2027-01-01'), tileDate('2027-01-22')]).toEqual([{ day: '1º', month: 'jan' }, { day: '22', month: 'jan' }])
  })

  it('jornal só abre em https; o resto abre no app', () => {
    const link = (target: BellNotice['target']) => noticeLink(item({ target }))
    expect(link({ screen: 'external', url: 'https://exemplo.com/a' })).toEqual({ to: 'https://exemplo.com/a', external: true })
    expect(link({ screen: 'external', url: 'javascript:alert(1)' })).toBeNull()
    expect(link({ screen: 'asset', symbol: 'PETR4' })?.to).toBe('/ativo/b3/PETR4')
    expect(link({ screen: 'fixed_income', symbol: 'CDB 1' })?.to).toBe('/carteira?papel=CDB%201')
    expect(link({ screen: 'fixed_income' })?.to).toBe('/carteira')
    expect(noticeLink(item({ kind: 'missing_rate', target: { screen: 'fixed_income' } }))?.to).toBe('/carteira/taxas')
    expect(link({ screen: 'order', order_id: 'abc' })?.to).toBe('/ordens/abc')
  })

  it('contador some com zero e para em 9+', () => {
    expect([0, 1, 9, 10].map(badgeText)).toEqual(['', '1', '9', '9+'])
  })
})
