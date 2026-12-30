import type { AssetClass, AssetEvent, AssetEvents } from '~/types/api'
import { assetUnit } from './asset-label'
import { formatDay, formatMoney, formatShare } from './br-format'

export const JCP_HELP = 'Juros sobre capital próprio: outra forma de a empresa dividir o lucro. Tem imposto de 17,5%, já descontado antes de cair na sua conta.'
export const RECORD_DATE_HELP = 'Quem tem o ativo no fim deste dia recebe o provento. É a data-com.'

export const PAYOUT_KIND: Record<AssetEvent['kind'], string> = { dividend: 'Dividendo', jcp: 'JCP', fii_income: 'Rendimento', other: 'Provento' }

/** Valor por ação ou cota: até 4 casas quando os centavos não bastam. */
export function unitMoney(value: number): string {
  const inCents = Math.abs(value * 100 - Math.round(value * 100)) < 1e-6
  return formatMoney(value, { decimals: inCents ? 2 : 4 })
}

export interface PayoutView {
  kind: string
  isJcp: boolean
  /** O que cai na conta; sem regra de imposto, o valor cheio. */
  amount: string
  /** `R$ 0,1775 antes do imposto`, ou só `antes do imposto` quando não há valor líquido. */
  beforeTax: string | null
  recordDate: string
  paymentDate: string
  status: string
  /** Linhas do celular. */
  payment: string
  entitlement: string
}

export function payoutView(event: AssetEvent, now = new Date()): PayoutView {
  const net = event.net_per_unit
  const paid = event.status === 'paid'
  const [record, payment] = [formatDay(event.record_date, now), event.payment_date ? formatDay(event.payment_date, now) : null]
  return {
    kind: PAYOUT_KIND[event.kind],
    isJcp: event.kind === 'jcp',
    amount: unitMoney(net ?? event.gross_per_unit),
    beforeTax: net == null ? 'antes do imposto' : net < event.gross_per_unit ? `${unitMoney(event.gross_per_unit)} antes do imposto` : null,
    recordDate: record,
    paymentDate: payment ?? 'A definir',
    status: paid ? 'Pago' : 'Anunciado',
    payment: payment ? `${paid ? 'Pago em' : 'Paga em'} ${payment}` : 'Pagamento sem data',
    // A data-com pode já ter passado mesmo antes do pagamento.
    entitlement: `${event.record_date < now.toISOString().slice(0, 10) ? 'Quem tinha até' : 'Ter até'} ${record}`,
  }
}

/** `Pagou R$ 1,92 por ação em 12 meses, antes do imposto. É 5,0% do preço atual.` */
export function payoutsSummary(data: AssetEvents, assetClass: AssetClass): string {
  // Lista vazia pode ser coleta que ainda não rodou: não dá para dizer que o ativo não pagou.
  if (!data.events.length && !data.gross_per_unit_12m) return 'Ainda não temos proventos deste ativo.'
  if (!data.gross_per_unit_12m) return 'Não pagou proventos nos últimos 12 meses.'
  const share = data.yield_12m_pct == null ? '' : ` É ${formatShare(data.yield_12m_pct)} do preço atual.`
  return `Pagou ${formatMoney(data.gross_per_unit_12m)} por ${assetUnit(assetClass)} em 12 meses, antes do imposto.${share}`
}
