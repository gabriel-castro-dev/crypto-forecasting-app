/**
 * Avisos de mudança de regra (Design.md, seção 8). Os textos vêm de `content/mudancas`, um arquivo
 * por aviso, e só os aprovados entram no site: ver `config/rule-changes.ts`.
 */
import type { AssetClass } from '../types/api'
import type { Paper, PaperKind } from '../types/portfolio'
import { dayOf } from './br-format'

export interface RuleChange {
  id: string
  title: string
  topic: 'bolsa' | 'renda_fixa' | 'cripto' | 'imposto'
  /** Datas no formato `2027-01-01`. */
  effective_date: string
  published_on: string
  checked_on: string
  what_changes: string
  who: string
  when: string
  what_to_do: string
  affects: {
    asset_classes: AssetClass[]
    crypto_mode: boolean
    /** Renda fixa por tipo, porque a regra de LCI não é a de CDB. `issued_from`: só os títulos emitidos a partir deste dia. */
    papers?: { kinds: PaperKind[], issued_from?: string }
    /** O que o app não sabe sobre a pessoa, como "Não sabemos quais fundos têm esses títulos." */
    note?: string
  }
  sources: { label: string, url: string }[]
  correction?: { date: string, text: string }
}

/** `01/01/2027`, sempre com o ano: o aviso continua no ar em outros anos. */
export function fullDate(day: string): string {
  return day.split('-').reverse().join('/')
}

export function isInEffect(change: RuleChange, now = new Date()): boolean {
  return change.effective_date <= dayOf(now)
}

export function effectiveLabel(change: RuleChange, now = new Date()): string {
  return `${isInEffect(change, now) ? 'Vale desde' : 'Vai valer em'} ${fullDate(change.effective_date)}`
}

/** Primeiro as que vão valer, da mais próxima; depois as que já valem, da mais recente. */
export function sortRuleChanges(changes: readonly RuleChange[], now = new Date()): RuleChange[] {
  const byDate = (a: RuleChange, b: RuleChange) => a.effective_date.localeCompare(b.effective_date)
  return [
    ...changes.filter(change => !isInEffect(change, now)).sort(byDate),
    ...changes.filter(change => isInEffect(change, now)).sort(byDate).reverse(),
  ]
}

/** Partes do detalhe, na ordem da tela. A nota fecha "Para quem" quando não há bloco da carteira. */
export function ruleChangeSections(change: RuleChange, opts: { withNote?: boolean } = {}): { title: string, text: string }[] {
  const note = opts.withNote === false ? undefined : change.affects.note
  return [
    { title: 'O que muda', text: change.what_changes },
    { title: 'Para quem', text: note ? `${change.who} ${note}` : change.who },
    { title: 'A partir de quando', text: change.when },
    { title: 'O que fazer', text: change.what_to_do },
  ]
}

/** `**negrito**` é a única marcação aceita nos textos. */
export function boldParts(text: string): { text: string, bold: boolean }[] {
  return text.split(/\*\*(.+?)\*\*/).map((part, i) => ({ text: part, bold: i % 2 === 1 })).filter(part => part.text)
}

export interface Holdings {
  positions: readonly { symbol: string, asset_class?: AssetClass | null }[]
  papers?: readonly Pick<Paper, 'name' | 'kind' | 'issued_on'>[]
  usesCrypto?: boolean
}

/**
 * O aviso pode afetar esta pessoa? `symbols` são os ativos dela de um tipo listado no aviso, na
 * ordem recebida, e `papers`, os nomes dos títulos de renda fixa; em aviso de cripto os dois podem
 * vir vazios, porque a carteira ainda é só da B3. `spared`: títulos do tipo do aviso que seguem a
 * regra antiga; quem tem LCI lê o título do aviso e quer saber da sua.
 */
export function ruleChangeImpact(change: RuleChange, holdings: Holdings, now = new Date()): { mayAffect: boolean, symbols: string[], papers: string[], spared: string[] } {
  const { asset_classes, crypto_mode, papers: rule } = change.affects
  const symbols = holdings.positions
    .filter(position => position.asset_class && asset_classes.includes(position.asset_class))
    .map(position => position.symbol)
  // Título emitido antes da regra fica de fora. Sem a data de emissão, ele ainda pode ser afetado, a
  // não ser que a regra nem tenha começado: o que a pessoa já tem foi emitido antes dela.
  const today = dayOf(now)
  const ofKind = (holdings.papers ?? []).filter(paper => rule?.kinds.includes(paper.kind))
  const isOlder = ({ issued_on }: Pick<Paper, 'issued_on'>) => !!rule?.issued_from && (issued_on || today) < rule.issued_from
  const papers = [...new Set(ofKind.filter(paper => !isOlder(paper)).map(paper => paper.name))]
  const spared = ofKind.filter(isOlder).map(paper => paper.name)
  return { mayAffect: symbols.length + papers.length > 0 || (crypto_mode && !!holdings.usesCrypto), symbols, papers, spared }
}

/** Avisos já abertos: de quem e quais, só neste aparelho. */
export const CHANGES_OPENED_KEY = 'ic:changes-opened'

/** O dia em que o aviso ficou como está. Corrigido, ele volta a contar como novo. */
const lastTouched = (change: RuleChange) => change.correction?.date ?? change.published_on
export const noticeVersion = (change: RuleChange) => `${change.id}@${lastTouched(change)}`

const NEW_FOR_DAYS = 30
const daysBetween = (from: string, to: string) => (Date.parse(to) - Date.parse(from)) / 86_400_000

/**
 * A mudança que entra no Início, no máximo uma (Design.md, seção 2): pode afetar a carteira, é nova
 * para a pessoa e não é regra antiga publicada agora. Com duas, a que começa a valer primeiro.
 */
export function ruleChangeForHome(
  changes: readonly RuleChange[],
  input: { positions: Holdings['positions'], opened: readonly string[], now?: Date },
): { change: RuleChange, symbols: string[] } | null {
  const today = dayOf(input.now ?? new Date())
  const [first] = changes
    .filter(change => !input.opened.includes(noticeVersion(change))
      && daysBetween(lastTouched(change), today) <= NEW_FOR_DAYS
      && daysBetween(change.effective_date, change.published_on) <= NEW_FOR_DAYS)
    .map(change => ({ change, symbols: ruleChangeImpact(change, { positions: input.positions }).symbols }))
    .filter(({ symbols }) => symbols.length)
    .sort((a, b) => a.change.effective_date.localeCompare(b.change.effective_date))
  return first ?? null
}

/** Pode afetar KNCR11 e HGLG11 · com mais de 3: Pode afetar KNCR11, HGLG11 e mais 2. */
export function mayAffectLabel(symbols: readonly string[]): string {
  if (!symbols.length) return ''
  const names = symbols.length > 3 ? [...symbols.slice(0, 2), `mais ${symbols.length - 2}`] : [...symbols]
  const last = names.pop()
  return `Pode afetar ${names.length ? `${names.join(', ')} e ${last}` : last}`
}
