import { describe, expect, it } from 'vitest'
import type { Notice } from '../../app/utils/notifications'
import { noticeTile } from '../../app/utils/notifications'
import { issueNotice, seeNowList } from '../../app/utils/see-now'
import { notices } from '../e2e/home-data'

const now = new Date('2026-12-30T17:00:00Z')
const [order, maturity, , risk] = notices as [Notice, Notice, Notice, Notice]
const outdated = issueNotice({ kind: 'outdated', since: '2026-11-01' }, now)!
const unknown = issueNotice({ kind: 'unrecognized', items: [{ source_symbol: 'ELET3', quantity: 40, first_date: '2021-03-10' }] }, now)!

describe('para ver agora', () => {
  it('pendência da carteira entra depois do que a API escolheu e antes do que só informa', () => {
    expect(seeNowList([order, risk], [unknown, outdated]).map(notice => notice.title)).toEqual([order.title, 'Um ativo precisa de você', risk.title])
    expect(seeNowList([order, maturity, risk], [unknown])).toEqual([order, maturity, unknown])
    expect(seeNowList([], [outdated])).toEqual([outdated])
  })
  it('cada pendência diz o que é, com data ou código no quadradinho', () => {
    const sales = issueNotice({ kind: 'sales', month: '2026-11', deadline: '2026-12-30' }, now)!
    expect(sales).toMatchObject({ title: 'Suas vendas de novembro tiveram ganho', detail: [expect.stringContaining('o prazo de pagamento é 30/12')] })
    expect(noticeTile(sales).date).toBe('2026-12-30')
    expect(noticeTile(unknown)).toEqual({ assetClass: null, date: null, code: 'ELET3' })
    expect(outdated.title).toBe('Sua carteira mudou desde novembro?')
    // A diferença com a B3 já vem da API.
    expect(issueNotice({ kind: 'difference', items: [] })).toBeNull()
  })
})
