import type { AssetClass, AssetEvent, AssetEvents } from '~/types/api'
import { assetUnit } from './asset-label'
import { dayOf, formatDay, formatMoney, formatShare } from './br-format'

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
  /** Dia do pagamento, no quadradinho. */
  date: string | null
  /** `Anunciado. Ter até 30/12`. */
  text: string
}

export function payoutView(event: AssetEvent, now = new Date()): PayoutView {
  const net = event.net_per_unit
  return {
    kind: PAYOUT_KIND[event.kind],
    isJcp: event.kind === 'jcp',
    amount: unitMoney(net ?? event.gross_per_unit),
    beforeTax: net == null ? 'antes do imposto' : net < event.gross_per_unit ? `${unitMoney(event.gross_per_unit)} antes do imposto` : null,
    date: event.payment_date ?? null,
    // A data-com pode já ter passado mesmo antes do pagamento.
    text: [
      event.status === 'paid' ? 'Pago.' : 'Anunciado.',
      event.payment_date ? '' : 'Ainda sem data de pagamento.',
      `${event.record_date < dayOf(now) ? 'Quem tinha até' : 'Ter até'} ${formatDay(event.record_date, now)}`,
    ].filter(Boolean).join(' '),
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
