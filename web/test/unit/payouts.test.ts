import { describe, expect, it } from 'vitest'
import type { AssetEvent } from '~/types/api'
import { payoutView, payoutsSummary } from '~/utils/payouts'

const now = new Date('2026-12-30T15:00:00Z')
const text = (value: string | null) => value?.replaceAll('\u00a0', ' ')
const event = (patch: Partial<AssetEvent>): AssetEvent => ({
  kind: 'jcp', status: 'announced', gross_per_unit: 0.1775, net_per_unit: 0.1464, tax_status: 'estimated', record_date: '2026-12-30', payment_date: '2027-01-29', source: 'teste', ...patch,
})

describe('proventos', () => {
  it('mostra o líquido e o valor antes do imposto', () => {
    const jcp = payoutView(event({}), now)
    expect(text(jcp.amount)).toBe('R$ 0,1464')
    expect(text(jcp.beforeTax)).toBe('R$ 0,1775 antes do imposto')
    expect(jcp).toMatchObject({ kind: 'JCP', date: '2027-01-29', text: 'Anunciado. Ter até 30/12' })
  })

  it('sem regra de imposto avisa; sem data de pagamento não inventa', () => {
    const other = payoutView(event({ kind: 'other', net_per_unit: null, tax_status: 'unknown', gross_per_unit: 1.1, payment_date: null, record_date: '2026-12-10' }), now)
    expect(text(other.amount)).toBe('R$ 1,10')
    expect(other).toMatchObject({ beforeTax: 'antes do imposto', date: null, text: 'Anunciado. Ainda sem data de pagamento. Quem tinha até 10/12' })
    expect(payoutView(event({ status: 'paid', record_date: '2025-11-18' }), now).text).toBe('Pago. Quem tinha até 18/11/2025')
    expect(payoutView(event({ kind: 'dividend', net_per_unit: 0.1775 }), now).beforeTax).toBeNull()
  })

  it('resumo de 12 meses', () => {
    expect(text(payoutsSummary({ events: [], gross_per_unit_12m: 1.92, yield_12m_pct: 5 }, 'fii'))).toBe('Pagou R$ 1,92 por cota em 12 meses, antes do imposto. É 5,0% do preço atual.')
    expect(payoutsSummary({ events: [event({ status: 'paid', payment_date: '2024-05-10' })], gross_per_unit_12m: 0 }, 'stock')).toBe('Não pagou proventos nos últimos 12 meses.')
    expect(payoutsSummary({ events: [], gross_per_unit_12m: 0 }, 'stock')).toBe('Ainda não temos proventos deste ativo.')
  })
})
