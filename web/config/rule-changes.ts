import { readdirSync, readFileSync } from 'node:fs'
import { basename, join } from 'node:path'
import { z } from 'zod'
import type { RuleChange } from '../app/utils/rule-changes'

const OFFICIAL_DOMAINS = ['gov.br', 'leg.br', 'b3.com.br']

/** O app informa e a pessoa decide. O tom do resto fica para a revisão. */
const ADVICE = /(?<!\p{L})(compre|recomendamos|recomendável|invista|aproveite|vend[ae] (já|agora|seus?|suas?)|(deve|deveria|precisa|vale a pena|melhor) (comprar|vender))(?!\p{L})/iu

const text = z.string().trim().min(1, 'campo vazio').refine(value => !ADVICE.test(value), 'o texto parece recomendação de compra ou venda')
const day = z.iso.date('data inválida: use 2027-01-31')

function isOfficial(value: string): boolean {
  if (!URL.canParse(value)) return false
  const { protocol, hostname, username, port } = new URL(value)
  return protocol === 'https:' && !username && !port
    && OFFICIAL_DOMAINS.some(domain => hostname === domain || hostname.endsWith(`.${domain}`))
}

const published = z.strictObject({
  id: z.string().regex(/^[a-z0-9]+(-[a-z0-9]+)*$/, 'use só letras minúsculas, números e hífen'),
  title: text,
  topic: z.enum(['bolsa', 'renda_fixa', 'cripto', 'imposto']),
  effective_date: day,
  published_on: day,
  checked_on: day,
  what_changes: text,
  who: text,
  when: text,
  what_to_do: text,
  affects: z.strictObject({
    asset_classes: z.array(z.enum(['stock', 'etf', 'fii', 'bdr', 'crypto'])),
    crypto_mode: z.boolean(),
    papers: z.strictObject({
      kinds: z.array(z.enum(['cdb', 'rdb', 'lc', 'lci', 'lca', 'lcd', 'lig', 'lf', 'cri', 'cra', 'debenture', 'treasury', 'other'])).min(1, 'falta o tipo de título'),
      issued_from: day.optional(),
    }).optional(),
    note: text.optional(),
  }),
  sources: z.array(z.strictObject({
    label: text,
    url: z.string().refine(isOfficial, `a fonte precisa ser https e de ${OFFICIAL_DOMAINS.join(', ')}`),
  })).min(1, 'falta a fonte oficial'),
  correction: z.strictObject({ date: day, text }).optional(),
}) satisfies z.ZodType<RuleChange>

const file = published.extend({
  /** Só `true` publica. */
  approved: z.boolean(),
  /** Nota para quem revisa. Nunca vai para o site. */
  review_note: z.string().optional(),
})

export type RuleChangeFile = z.infer<typeof file>

/** Lê e valida todos os avisos, inclusive rascunhos. Arquivo inválido interrompe o build. */
export function readRuleChanges(dir: string): RuleChangeFile[] {
  return readdirSync(dir).filter(name => name.endsWith('.json')).sort().map((name) => {
    const fail = (reason: string) => new Error(`Aviso inválido em ${name}:\n${reason}`)
    let content: unknown
    try {
      content = JSON.parse(readFileSync(join(dir, name), 'utf8'))
    } catch (error) {
      throw fail(String(error))
    }
    const result = file.safeParse(content)
    if (!result.success) throw fail(z.prettifyError(result.error))
    // Também impede `id` repetido.
    if (result.data.id !== basename(name, '.json')) throw fail(`o id precisa ser igual ao nome do arquivo, sem .json: ${result.data.id}`)
    return result.data
  })
}

/** O que vai para o site: só os aprovados, sem os campos de revisão. */
export function publishedRuleChanges(files: readonly RuleChangeFile[]): RuleChange[] {
  return files.filter(change => change.approved).map(change => published.strip().parse(change))
}
