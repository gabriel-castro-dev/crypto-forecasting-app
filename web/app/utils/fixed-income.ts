import type { Indexer, Paper, PaperKind, PaperMovement } from '~/types/portfolio'
import { formatNumber } from './format'

/** Textos de renda fixa. A taxa é sempre a que a API deu: nada aqui estima. */
export const PAPER_KINDS: Record<PaperKind, string> = {
  cdb: 'CDB',
  lci: 'LCI',
  lca: 'LCA',
  lig: 'LIG',
  treasury: 'Tesouro Direto',
  rdb: 'RDB',
  lc: 'LC',
  lcd: 'LCD',
  lf: 'LF',
  cri: 'CRI',
  cra: 'CRA',
  debenture: 'Debênture',
  other: 'Outro',
}

export const INDEXERS: Record<Indexer, { label: string, unit: string }> = {
  cdi: { label: '% do CDI', unit: '% do CDI' },
  cdi_plus: { label: 'CDI +', unit: '% ao ano' },
  prefixed: { label: 'Prefixado', unit: '% ao ano' },
  ipca: { label: 'IPCA +', unit: '% ao ano' },
  selic: { label: 'Selic +', unit: '% ao ano' },
  other: { label: 'Outro índice +', unit: '% ao ano' },
}

/** `110% do CDI`, `IPCA + 6,2%`, `12,5% ao ano`. */
export function rateText(indexer: Indexer, rate: number): string {
  const value = `${formatNumber(rate, rate % 1 ? 2 : 0).replace(/(,\d)0$/, '$1')}%`
  if (indexer === 'cdi') return `${value} do CDI`
  if (indexer === 'prefixed') return `${value} ao ano`
  const index = { cdi_plus: 'CDI', ipca: 'IPCA', selic: 'Selic', other: 'Índice' }[indexer]
  return rate ? `${index} + ${value}` : index
}

type Rated = Pick<Paper, 'indexer' | 'rate' | 'inferred_rate' | 'rate_source'>

/** Conta aproximada: 103,18% do CDI é um CDB de 103%. As casas a mais só confundiriam. */
function roundRate(rate: number): number {
  const whole = Math.round(rate)
  return Math.abs(rate - whole) <= 0.25 ? whole : Math.round(rate * 10) / 10
}

/** A taxa em uso e de onde ela veio. `null` quando ninguém sabe. */
export function paperRate(paper: Rated): { indexer: Indexer, rate: number, calculated: boolean } | null {
  if (paper.rate != null && paper.indexer) return { indexer: paper.indexer, rate: paper.rate, calculated: false }
  // A dedução é em % do CDI, menos no prefixado (contrato de `inferred_rate`).
  if (paper.inferred_rate != null) return { indexer: paper.indexer === 'prefixed' ? 'prefixed' : 'cdi', rate: paper.indexer === 'prefixed' ? Math.round(paper.inferred_rate * 10) / 10 : roundRate(paper.inferred_rate), calculated: true }
  return null
}

/** Só a pessoa resolve. Índice que o app não tem (IPCA) não é falta de taxa. */
export function needsRate(paper: Pick<Paper, 'basis' | 'cost_reason'>): boolean {
  return paper.basis === 'cost' && paper.cost_reason === 'rate_unknown'
}

/** O quadradinho comporta uma palavra curta. */
export function paperTile(kind: PaperKind): string {
  if (kind === 'treasury') return 'Tesouro'
  if (kind === 'debenture') return 'Deb.'
  return kind === 'other' ? 'Papel' : PAPER_KINDS[kind]
}

const TAX_FREE: readonly PaperKind[] = ['lci', 'lca', 'lcd', 'lig', 'cri', 'cra']

/** Imposto estimado hoje: `exempt` para os papéis isentos, `null` sem conta possível. */
export function paperTax(paper: Pick<Paper, 'kind' | 'tax'>): { amount: number, net: number, exempt: boolean, label: string } | null {
  if (!paper.tax) return null
  const amount = paper.tax.income_tax + paper.tax.iof
  return { amount, net: paper.tax.net_value, exempt: amount === 0 && TAX_FREE.includes(paper.kind), label: paper.tax.iof ? 'IR e IOF estimados' : 'IR estimado' }
}

export const PAPER_MOVEMENTS: Record<PaperMovement['kind'], string> = {
  application: 'Aplicação',
  opening: 'Posição informada',
  redemption: 'Resgate',
  sale: 'Venda',
  interest: 'Juros recebidos',
}

/** Quanto do prazo já passou, de 0 a 100. */
export function termProgress(start: string, end: string, today: string): number {
  const [from, to, now] = [start, end, today].map(Date.parse) as [number, number, number]
  return to > from ? Math.min(100, Math.max(0, (now - from) / (to - from) * 100)) : 100
}
