import type { components } from '../types/openapi'
import type { RouteLocationRaw } from 'vue-router'
import type { WealthClass } from './asset-class'
import { assetPath } from './assets'
import { dayOf, formatDay, relativeDay } from './br-format'
import { MONTHS_SHORT } from './portfolio'
import { fullDate, isInEffect, mayAffectLabel, noticeVersion, ruleChangeForHome, type Holdings, type RuleChange } from './rule-changes'

type Schemas = components['schemas']
export type BellNotice = Schemas['NoticeOut']
/** `see_now`: chaves do que está em "Para ver agora" no Início, na ordem de lá. */
export type Notifications = Schemas['NotificationsOut']
export interface RuleChangeNotice extends Omit<BellNotice, 'kind' | 'target'> {
  kind: 'rule_change'
  target: { screen: 'rule_change', id: string }
}
/** Pendência que a API não manda como aviso; só aparece em "Para ver agora", no Início. */
export interface IssueNotice extends Omit<BellNotice, 'kind' | 'target'> {
  kind: 'issue'
  target: { screen: 'issue' }
}
export type Notice = BellNotice | RuleChangeNotice | IssueNotice

const RULE_CHANGE = 'rule_change:'

/**
 * Avisos do sino com a mudança de regra, no máximo uma. A API calcula os outros; os textos de regra
 * aprovados só existem no site (`#build/mudancas`), e a API guarda apenas quais foram lidos.
 */
export function withRuleChange(
  bell: Notifications, changes: readonly RuleChange[], positions: Holdings['positions'], now = new Date(),
): { items: Notice[], unread: number } {
  const read = bell.read_rule_changes.map(key => key.slice(RULE_CHANGE.length))
  const found = ruleChangeForHome(changes, { positions, opened: read, now })
    ?? ruleChangeForHome(changes, { positions, opened: [], now })
  if (!found) return { items: bell.items, unread: bell.unread_count }
  const { change, symbols } = found
  const isRead = read.includes(noticeVersion(change))
  const classes = new Set(positions.filter(position => symbols.includes(position.symbol)).map(position => position.asset_class))
  const notice: RuleChangeNotice = {
    key: RULE_CHANGE + noticeVersion(change),
    kind: 'rule_change',
    importance: 'medium',
    date: change.correction?.date ?? change.published_on,
    symbol: null,
    source_name: null,
    title: change.title,
    detail: [`${isInEffect(change, now) ? 'Vale desde' : 'Vai valer em'} ${fullDate(change.effective_date)}. ${mayAffectLabel(symbols)}.`],
    target: { screen: 'rule_change', id: change.id },
    is_read: isRead,
    // A cor só entra quando a regra é de uma classe só.
    asset_class: classes.size === 1 ? [...classes][0] : null,
    label: 'Regra',
    event_date: change.effective_date,
  }
  // Depois do que pede resposta, antes do resto.
  const position = bell.items.filter(item => item.importance === 'high').length
  const items = [...bell.items.slice(0, position), notice, ...bell.items.slice(position)]
  return { items, unread: bell.unread_count + Number(!isRead) }
}

/** Os três grupos do painel do sino, na ordem da tela (Design.md, seção 6). */
export function noticeGroups(items: readonly Notice[], seeNow?: readonly string[]): { now: Notice[], portfolio: Notice[], press: Notice[] } {
  const now = seeNow
    ? seeNow.map(key => items.find(item => item.key === key)).filter(item => item !== undefined)
    : items.filter(item => item.importance === 'high').slice(0, 3)
  const others = items.filter(item => !now.includes(item))
  return {
    now,
    portfolio: others.filter(item => item.kind !== 'news'),
    press: others.filter(item => item.kind === 'news').slice(0, 3),
  }
}

/** Palavra do quadradinho quando a API não manda `label` nem o código do papel. */
const KIND_WORD: Record<Notice['kind'], string> = {
  order_answer: 'Ordem',
  quantity_difference: 'Saldo',
  maturity: 'Prazo',
  missing_rate: 'Taxa',
  payout_paid: 'Pago',
  payout_announced: 'Provento',
  material_fact: 'Fato',
  out_of_range: 'Preço',
  risk_change: 'Risco',
  news: 'Bolsa',
  rule_change: 'Regra',
  issue: 'Carteira',
}

/** O que o quadradinho mostra: a data do que vai acontecer; senão, o código do papel ou uma palavra. */
export function noticeTile(notice: Notice): { assetClass: WealthClass | null, date: string | null, code: string } {
  const symbol = notice.symbol ?? ('symbol' in notice.target ? notice.target.symbol : null)
  return {
    assetClass: notice.asset_class ?? null,
    date: ['maturity', 'rule_change', 'issue'].includes(notice.kind) ? notice.event_date ?? null : null,
    code: notice.label || symbol || KIND_WORD[notice.kind],
  }
}

/** Para onde o toque leva. Notícia de jornal abre em outra aba, só com endereço https. */
export function noticeLink(notice: Notice): { to: RouteLocationRaw, external: boolean } | null {
  const { target } = notice
  switch (target.screen) {
    case 'rule_change': return { to: `/mudancas/${target.id}`, external: false }
    case 'external': return target.url?.startsWith('https://') ? { to: target.url, external: true } : null
    case 'asset': return target.symbol ? { to: assetPath('b3', target.symbol), external: false } : null
    case 'asset_news': return target.symbol ? { to: { path: assetPath('b3', target.symbol), hash: '#noticias' }, external: false } : null
    case 'order': return { to: target.order_id ? `/ordens/${target.order_id}` : '/ordens', external: false }
    case 'orders': return { to: '/ordens', external: false }
    case 'payouts': return { to: '/carteira?aba=proventos', external: false }
    case 'differences': return { to: '/carteira/conferir', external: false }
    case 'fixed_income': return { to: '/carteira', external: false }
    default: return null
  }
}

/** `hoje`, `ontem` ou `28/12`. */
export function noticeDay(date: string, now = new Date()): string {
  const relative = relativeDay(date, now)
  return relative === 'hoje' || relative === 'ontem' ? relative : formatDay(date, now)
}

/** `22 jan`; o primeiro dia do mês é `1º`. */
export function tileDate(date: string): { day: string, month: string } {
  const [, month, day] = dayOf(date).split('-').map(Number)
  return { day: day === 1 ? '1º' : String(day), month: MONTHS_SHORT[month! - 1] ?? '' }
}

/** Contador do sino: some com zero e para em "9+". */
export function badgeText(unread: number): string {
  return unread > 9 ? '9+' : unread ? String(unread) : ''
}
