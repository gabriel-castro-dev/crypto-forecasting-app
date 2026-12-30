/** Dividendos anunciados pelas empresas, em Notícias. */
import type { MarketPayout } from '~/types/news'
import { assetUnit } from './asset-label'
import { dayOf, farYear, formatNearDay } from './br-format'
import { monthName } from './next-step'
import { PAYOUT_KIND, unitMoney } from './payouts'
import type { TextPart } from './text-parts'

/** `por ação`, `por cota`, `por unit`: a unit é uma ação com código terminado em 11. */
export function perUnit(payout: Pick<MarketPayout, 'asset_class' | 'symbol'>): string {
  return `por ${payout.asset_class === 'stock' && payout.symbol.endsWith('11') ? 'unit' : assetUnit(payout.asset_class)}`
}

/** `ter até 30/12`; depois do dia, `quem tinha até 23/12`. */
export function holdUntil(payout: Pick<MarketPayout, 'record_date'>, now = new Date()): string {
  return `${payout.record_date < dayOf(now) ? 'quem tinha' : 'ter'} até ${formatNearDay(payout.record_date, now)}`
}

export interface PayoutLine {
  detail: string
  /** Em reais, o que a pessoa recebe; `null` nas outras empresas. */
  receives: number | null
  /** Valor por ação ou cota, quando não há o que receber. */
  perUnit: string
  unit: string
}

/** Linha do bloco "Dividendos anunciados" e do celular. */
export function payoutLine(payout: MarketPayout, now = new Date()): PayoutLine {
  const unit = perUnit(payout)
  const year = farYear(payout.payment_date, now)
  const until = `${holdUntil(payout, now)}${year && `, paga ${year}`}`
  const gross = unitMoney(payout.gross_per_unit)
  const receives = payout.you_receive ?? null
  if (receives === null) return { detail: `${PAYOUT_KIND[payout.kind]}, ${until}`, receives, perUnit: gross, unit }
  // Quem recebe vê o valor já sem o imposto. Sem ele na resposta, o bruto diz que é bruto.
  const net = payout.net_per_unit
  const value = net != null ? `${unitMoney(net)} ${unit}` : `${gross} ${unit}${payout.tax_status === 'exempt' ? '' : ' antes do imposto'}`
  return { detail: `${value}, ${until}`, receives, perUnit: gross, unit }
}

/** Do pagamento mais próximo ao mais distante; sem data, no fim. */
export function byPayment(payouts: readonly MarketPayout[]): MarketPayout[] {
  return payouts.toSorted((a, b) => (a.payment_date ?? '9999').localeCompare(b.payment_date ?? '9999'))
}

/** O que abre o assunto Dividendos. `mine` nulo: sem carteira. */
export function payoutsHeadline(mine: readonly MarketPayout[] | null): { title: string, lead: TextPart[] } {
  if (!mine) return { title: 'Dividendos anunciados', lead: ['O que as empresas vão pagar, com o último dia para ter o papel.'] }
  const paying = mine.filter(payout => payout.you_receive != null)
  if (!paying.length) return { title: 'Nenhum dos seus papéis anunciou pagamento', lead: ['Embaixo, o que as outras empresas anunciaram.'] }
  const papers = new Set(paying.map(payout => payout.symbol)).size
  const total = paying.reduce((sum, payout) => sum + payout.you_receive!, 0)
  const months = new Set(paying.map(payout => payout.payment_date?.slice(0, 7) ?? ''))
  const [month] = months
  const when = months.size === 1 && month ? ` em ${monthName(month, new Date(`${month}-15`))}` : ''
  const unknown = paying.filter(payout => payout.tax_status === 'unknown').length
  const tax = !unknown ? 'já sem o imposto' : unknown === paying.length ? 'antes do imposto' : 'com parte ainda antes do imposto'
  return {
    title: `${papers} dos seus papéis ${papers === 1 ? 'anunciou' : 'anunciaram'} pagamento`,
    lead: ['Você deve receber ', { money: total }, `${when}, ${tax}.`],
  }
}
