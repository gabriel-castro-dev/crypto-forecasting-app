/** Escolha e texto das manchetes na tela Notícias. */
import type { LabelEffect, NewsItem } from '~/types/news'
import { CLASS_LOOK, type WealthClass } from './asset-class'
import { formatNearDay, formatTime, relativeDay } from './br-format'

const DAY_MS = 86_400_000
/** "Nos últimos 7 dias": o que a tela chama de novo. */
export const RECENT_DAYS = 7

/** `ontem, 21:40` · `28/12, 08:10` · `28/12` quando a fonte não informa a hora. */
export function headlineDate(item: Pick<NewsItem, 'published_at' | 'time_known'>, opts: { time?: boolean, now?: Date } = {}): string {
  const { time = true, now = new Date() } = opts
  const relative = relativeDay(item.published_at, now)
  const day = relative === 'hoje' || relative === 'ontem' ? relative : formatNearDay(item.published_at, now)
  return time && item.time_known ? `${day}, ${formatTime(item.published_at)}` : day
}

/** `Correio Financeiro` · `Fato relevante, CVM` · `Documento oficial, B3` */
export function headlineSource(item: Pick<NewsItem, 'kind' | 'filing_type' | 'title' | 'source_name'>): string {
  if (item.kind !== 'filing') return item.source_name
  // O título da B3 costuma ser só "Fato relevante": não repetir.
  const isFact = item.filing_type === 'material_fact' && !/^fato relevante/i.test(item.title)
  return `${isFact ? 'Fato relevante' : 'Documento oficial'}, ${item.source_name}`
}

export function isRecent(item: Pick<NewsItem, 'published_at'>, now = new Date()): boolean {
  return now.getTime() - Date.parse(item.published_at) <= RECENT_DAYS * DAY_MS
}

/** Opinião de analista fica sempre no grupo dela, mesmo citando um papel da pessoa. */
export const isOpinion = (item: Pick<NewsItem, 'topic'>) => item.topic === 'analysts'

/** Com muitas manchetes da mesma história, uma de cada assunto primeiro; a ordem segue a da API. */
export function variedHeadlines(items: readonly NewsItem[], count: number): NewsItem[] {
  const seen = new Set<string>()
  const firsts = items.filter((item) => {
    const subject = item.label?.id ?? item.topic ?? ''
    return !seen.has(subject) && seen.add(subject)
  })
  const kept = new Set([...new Set([...firsts, ...items])].slice(0, count))
  return items.filter(item => kept.has(item))
}

export type EffectMap = ReadonlyMap<string, { text: string, assetClass: WealthClass | null }>

const MAX_CODES = 2

function paperText(papers: readonly string[]): string {
  if (papers.length > 1) return 'a sua renda fixa'
  const [paper] = papers
  return paper ? `${/^(LC|LIG|LF|deb|letra|nota)/i.test(paper) ? 'a' : 'o'} ${paper}` : ''
}

function symbolsText(symbols: readonly string[], classes: ReadonlyMap<string, WealthClass>): string[] {
  if (symbols.length <= MAX_CODES) return [...symbols]
  const kinds = new Set(symbols.map(symbol => classes.get(symbol)))
  const [kind] = kinds
  if (kinds.size === 1 && kind) return [`${kind === 'stock' ? 'as suas' : 'os seus'} ${CLASS_LOOK[kind].plural.replace('Ações', 'ações')}`]
  return [...symbols.slice(0, MAX_CODES), `mais ${symbols.length - MAX_CODES}`]
}

/**
 * Por rótulo, o que costuma mexer com o que a pessoa tem: "Pode mexer com PETR4." A ligação vem de
 * uma tabela fixa do servidor, nunca da leitura da manchete.
 */
export function labelEffects(effects: readonly LabelEffect[], classes: ReadonlyMap<string, WealthClass>): EffectMap {
  return new Map(effects.flatMap(({ label, symbols, papers }) => {
    const names = [paperText(papers), ...symbolsText(symbols, classes)].filter(Boolean)
    if (!names.length) return []
    const assetClass = papers.length ? 'fixed_income' as const : classes.get(symbols[0]!) ?? null
    return [[label.id, { text: `Pode mexer com ${new Intl.ListFormat('pt-BR').format(names)}.`, assetClass }] as const]
  }))
}

/** A palavra do quadradinho em economia e mundo. */
export function headlineWord(item: Pick<NewsItem, 'label' | 'topic'>): string {
  return item.label?.name ?? { world: 'Mundo', economy: 'Brasil', market_close: 'Bolsa', tax: 'Imposto', payouts: 'Provento', companies: 'Empresa', analysts: 'Opinião' }[item.topic ?? 'economy']
}

/** `Notícias paradas desde 28/12, 20:40.`, depois de 24 h sem coleta. */
export function stoppedSince(updatedAt: string | null | undefined, now = new Date()): string | null {
  if (!updatedAt || now.getTime() - Date.parse(updatedAt) <= DAY_MS) return null
  return `Notícias paradas desde ${formatNearDay(updatedAt, now)}, ${formatTime(updatedAt)}.`
}

/** `Atualizado hoje, às 02:40.` */
export function collectedAt(updatedAt: string | null | undefined, now = new Date()): string {
  if (!updatedAt) return ''
  const relative = relativeDay(updatedAt, now)
  const day = relative === 'hoje' || relative === 'ontem' ? relative : `em ${formatNearDay(updatedAt, now)}`
  return `Atualizado ${day}, às ${formatTime(updatedAt)}.`
}
