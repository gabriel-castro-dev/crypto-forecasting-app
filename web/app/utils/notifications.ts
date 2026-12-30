import type { components } from '../types/openapi'
import { fullDate, isInEffect, mayAffectLabel, noticeVersion, ruleChangeForHome, type Holdings, type RuleChange } from './rule-changes'

type Schemas = components['schemas']
export type Notifications = Schemas['NotificationsOut']
export type Notice = Schemas['NoticeOut'] | RuleChangeNotice
export interface RuleChangeNotice extends Omit<Schemas['NoticeOut'], 'kind' | 'target'> {
  kind: 'rule_change'
  target: { screen: 'rule_change', id: string }
}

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
  const notice: RuleChangeNotice = {
    key: RULE_CHANGE + noticeVersion(change),
    kind: 'rule_change',
    importance: 'medium',
    date: change.correction?.date ?? change.published_on,
    event_date: change.effective_date,
    asset_class: null,
    symbol: null,
    label: 'Regra',
    source_name: null,
    title: change.title,
    detail: [`${isInEffect(change, now) ? 'Vale desde' : 'Vai valer em'} ${fullDate(change.effective_date)}. ${mayAffectLabel(symbols)}.`],
    target: { screen: 'rule_change', id: change.id },
    is_read: isRead,
  }
  // Depois do que pede resposta, antes do resto.
  const position = bell.items.filter(item => item.importance === 'high').length
  const items = [...bell.items.slice(0, position), notice, ...bell.items.slice(position)]
  return { items, unread: bell.unread_count + Number(!isRead) }
}
