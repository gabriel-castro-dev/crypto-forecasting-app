/**
 * O resumo do pregão em Notícias: título, datas e o efeito na carteira. Os números saem da API e as
 * frases são fixas. "Hoje" é o dia que a API informa, e não o do aparelho.
 */
import type { MarketSession, NewsItem, SessionNumbers } from '~/types/news'
import { dayOf, formatNearDay, formatTime, relativeDay } from './br-format'
import { formatNumber, formatPercent } from './format'

type PortfolioDay = NonNullable<SessionNumbers['portfolio']>

/** Menos que isto é "ficou parada". */
const FLAT_PCT = 0.05
/** Papéis da pessoa embaixo da linha. */
const MINE = 6

const isFlat = (pct: number) => Math.abs(pct) < FLAT_PCT
const noonOf = (day: string) => new Date(`${day}T15:00:00Z`)

/** `terça` */
export function weekdayOf(day: string): string {
  return new Intl.DateTimeFormat('pt-BR', { weekday: 'long', timeZone: 'America/Sao_Paulo' }).format(noonOf(day)).replace('-feira', '')
}

/** `hoje`, `ontem`, `na sexta` ou `em 23/12`. */
function whenOf(day: string, now: Date): string {
  const relative = relativeDay(day, now)
  if (relative === 'hoje' || relative === 'ontem') return relative
  return relative ? `na ${relative}` : `em ${formatNearDay(day, now)}`
}

const dated = (day: string, now: Date) => `${weekdayOf(day)}, ${formatNearDay(day, now)}`

/** `subiu 0,21%`, `caiu 0,84%` */
const moved = (pct: number) => `${pct > 0 ? 'subiu' : 'caiu'} ${formatNumber(Math.abs(pct))}%`

function sessionTitle(day: string, pct: number | null | undefined, now: Date): string {
  if (pct == null) return `Como foi a bolsa ${whenOf(day, now)}`
  return `A bolsa ${isFlat(pct) ? 'ficou parada' : moved(pct)} ${whenOf(day, now)}`
}

/** `A bolsa volta na segunda, 04/01, às 10h.` */
function reopening(at: string, now: Date): string {
  const day = dayOf(at)
  const isTomorrow = day === dayOf(new Date(now.getTime() + 86_400_000))
  const [hour, minutes] = formatTime(at).split(':')
  return `A bolsa volta ${isTomorrow ? `amanhã, ${formatNearDay(day, now)}` : `na ${dated(day, now)}`}, às ${Number(hour)}h${minutes === '00' ? '' : minutes}.`
}

export interface MarketDayView {
  title: string
  /** Embaixo do título, no lugar do efeito na carteira. */
  lead: string | null
  /** De quando são os números. */
  date: string
  /** Some no celular. */
  more: string
  /** Hoje não tem pregão: o efeito na carteira vai junto da data. */
  isClosedDay: boolean
  /** Só de um pregão: o da data acima. */
  numbers: SessionNumbers | null
  /** Só na noite em que os números ainda não chegaram, e do pregão que acabou. */
  headlines: NewsItem[]
}

/**
 * O que o topo mostra. Na noite do pregão a API manda as manchetes dele e os números do anterior:
 * aqui entra um ou outro, nunca os dois juntos. `null` quando não há nem número nem manchete.
 */
export function marketDayView(session: MarketSession): MarketDayView | null {
  const { today, closed_session: closed } = session
  const now = noonOf(today.date)
  const waiting = session.status === 'headlines_only'
  const headlines = waiting ? session.headlines : []
  const numbers = headlines.length ? null : session.numbers ?? null
  if (!numbers && !headlines.length) return null

  const late = `Os números de ${dated(closed, now)}, ainda não chegaram.`
  if (!today.has_session) {
    return {
      title: 'Hoje a bolsa não abre',
      lead: [today.closed_reason && `${today.closed_reason}.`, reopening(today.next_opening, now)].filter(Boolean).join(' '),
      date: numbers ? `Os números abaixo são do último pregão, ${dated(numbers.session_date, now)}.` : late,
      more: numbers && waiting ? late : '',
      isClosedDay: true,
      numbers,
      headlines,
    }
  }
  if (!numbers) {
    const justClosed = closed === today.date
    return {
      title: justClosed ? 'A bolsa já fechou hoje' : `Como foi a bolsa ${whenOf(closed, now)}`,
      lead: `${justClosed ? 'Os números entram de manhã.' : 'Os números ainda não chegaram.'} Por enquanto, veja o que os jornais publicaram.`,
      date: `Pregão de ${dated(closed, now)}.`,
      more: '',
      isClosedDay: false,
      numbers,
      headlines,
    }
  }
  const day = numbers.session_date
  const more = waiting ? late : day < today.date ? 'O resumo de hoje sai depois do fechamento.' : ''
  return {
    title: sessionTitle(day, numbers.ibovespa?.change_pct, now),
    lead: null,
    date: day === today.date ? `Pregão de hoje, ${formatNearDay(day, now)}, já fechado.` : `Pregão de ${dated(day, now)}.`,
    more,
    isClosedDay: false,
    numbers,
    headlines,
  }
}

export interface PortfolioEffect {
  /** `A sua parte na bolsa subiu 0,26%` */
  text: string
  /** Em reais; `null` quando não mudou. */
  change: number | null
  /** `+0,21%`, quando a frase ainda não diz a porcentagem. */
  pct: string | null
  /** `ITUB4 puxou para cima` e `PETR4 e WEGE3 seguraram`: a segunda some no celular. */
  pulled: string
  held: string
}

const joinNames = (names: readonly string[]) => new Intl.ListFormat('pt-BR').format(names)

/** Os até três papéis que mais pesaram; quem puxou aparece sempre. */
function reasonOf(day: PortfolioDay): Pick<PortfolioEffect, 'pulled' | 'held'> {
  const rises = day.change > 0
  const heaviest = day.items.filter(item => item.change).sort((a, b) => Math.abs(b.change) - Math.abs(a.change))
  const leader = heaviest.find(item => (item.change > 0) === rises)
  if (!leader) return { pulled: '', held: '' }
  const shown = [leader, ...heaviest.filter(item => item !== leader).slice(0, 2)]
  const side = (same: boolean) => heaviest.filter(item => shown.includes(item) && ((item.change > 0) === rises) === same).map(item => item.symbol)
  const [pulled, held] = [side(true), side(false)]
  return {
    pulled: `${joinNames(pulled)} ${pulled.length > 1 ? 'puxaram' : 'puxou'} para ${rises ? 'cima' : 'baixo'}`,
    held: held.length ? `${joinNames(held)} ${held.length > 1 ? 'seguraram' : 'segurou'}` : '',
  }
}

/** Bolsa com bolsa: renda fixa e fundos ficam de fora. */
export function portfolioEffect(numbers: SessionNumbers): PortfolioEffect | null {
  const day = numbers.portfolio
  if (!day?.items.length) return null
  const none = { change: null, pct: null, pulled: '', held: '' }

  const [only] = day.items
  if (day.items.length === 1 && !day.without_close.length && only?.change_pct != null) {
    const own = only.change_pct
    const index = numbers.ibovespa?.change_pct
    const name = `O seu ${only.symbol}`
    if (!only.change) return { ...none, text: `${name} ficou parado` }
    if (index == null || isFlat(index)) return { ...none, text: `${name} ${moved(own)}`, change: only.change }
    return {
      ...none,
      text: `${name} foi ${(own > 0) === (index > 0) ? 'junto' : 'para o outro lado'}`,
      change: only.change,
      pct: formatPercent(own),
    }
  }
  if (!day.change) return { ...none, text: 'A sua parte na bolsa ficou parada' }
  return {
    text: `A sua parte na bolsa ${day.change_pct == null ? 'mudou' : moved(day.change_pct)}`,
    change: day.change,
    pct: null,
    ...reasonOf(day),
  }
}

/** Os papéis da pessoa que mais mudaram o valor da carteira, em reais. */
export function heaviestOfMine(day: PortfolioDay | null | undefined) {
  return [...(day?.items ?? [])]
    .flatMap(item => (item.change_pct == null ? [] : [{ ...item, change_pct: item.change_pct }]))
    .sort((a, b) => Math.abs(b.change) - Math.abs(a.change))
    .slice(0, MINE)
}

/** A nota embaixo da linha. */
export function dayLineNote(numbers: SessionNumbers): string {
  const [up] = numbers.gainers
  const [down] = numbers.losers
  const both = up && down
    ? `${up.name} teve a maior alta e ${down.name}, a maior queda.`
    : up ? `${up.name} teve a maior alta.` : down ? `${down.name} teve a maior queda.` : ''
  const mine = numbers.portfolio?.items.length ?? 0
  return [
    both && `Entre as ações mais negociadas, ${both}`,
    mine > 1 ? 'Embaixo, os seus papéis que mais mudaram o valor da carteira.' : mine === 1 ? 'Renda fixa e fundos não têm preço de pregão.' : '',
  ].filter(Boolean).join(' ')
}
