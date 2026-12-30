import type { Move, NewsItem } from '~/types/news'
import { formatDay, formatTime } from './br-format'
import { formatNumber } from './format'

/** Textos em "Por que mexeu?"; a API pode mandar mais, e o resto fica em "Notícias e documentos". */
export const MOVE_ITEMS = 3

const BENCHMARK_NAME = { IBOV: 'o Ibovespa', BTC: 'o Bitcoin' } as const

/** `28/12, 19:10`; só `28/12` quando a fonte não informa a hora. */
export function newsDate(item: { published_at: string, time_known: boolean }, now = new Date()): string {
  const day = formatDay(item.published_at, now)
  return item.time_known ? `${day}, ${formatTime(item.published_at)}` : day
}

/** Endereço que pode virar link, ou `null`. O texto vem de fora: só `https`. */
export function safeUrl(url: string): string | null {
  return /^https:\/\//i.test(url) ? url : null
}

/** `Documento oficial, CVM` ou o nome do jornal. */
export function newsSource(item: Pick<NewsItem, 'kind' | 'source_name'>): string {
  return item.kind === 'filing' ? `Documento oficial, ${item.source_name}` : item.source_name
}

/** O que o leitor de tela diz no link inteiro. */
export function newsLinkLabel(item: NewsItem, now = new Date()): string {
  const source = item.kind === 'filing' ? `documento oficial, ${item.source_name}` : item.source_name
  return `${item.title}, ${source}, ${newsDate(item, now)}, abre em outra aba`
}

function changeText(pct: number): string {
  const size = formatNumber(Math.abs(pct))
  if (size === formatNumber(0)) return 'ficou estável'
  return `${pct > 0 ? 'subiu' : 'caiu'} ${size}%`
}

/** O fato e a comparação, sem dizer causa: "PETR4 caiu 2,14% em 29/12. No mesmo dia, o Ibovespa subiu 0,58%." */
export function moveSentence(move: Move, code: string, now = new Date()): string {
  const fact = `${code} ${changeText(move.return_pct)} em ${formatDay(move.session_date, now)}.`
  if (!move.benchmark || move.benchmark_return_pct == null) return fact
  return `${fact} No mesmo dia, ${BENCHMARK_NAME[move.benchmark]} ${changeText(move.benchmark_return_pct)}.`
}

/** Tira o que já está em "Por que mexeu?" e o que veio em duas páginas. */
export function otherNews(loaded: readonly NewsItem[], alreadyShown: readonly NewsItem[]): NewsItem[] {
  const seen = new Set(alreadyShown.map(item => item.id))
  return loaded.filter(item => !seen.has(item.id) && seen.add(item.id))
}

export function noNewsSentence(sources: readonly string[]): string {
  const names = new Intl.ListFormat('pt-BR', { type: 'conjunction' }).format(sources)
  return `Nenhuma notícia encontrada nas fontes que acompanhamos${names ? `: ${names}` : ''}.`
}
