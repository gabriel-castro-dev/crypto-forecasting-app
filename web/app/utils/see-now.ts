import { formatDay } from './br-format'
import { monthName, type NextStep } from './next-step'
import type { IssueNotice, Notice } from './notifications'
import { SPLIT_NOUN } from './splits'

/** Uma pendência do `/summary` escrita como aviso. A diferença com a B3 já vem da API. */
export function issueNotice(step: NextStep, now = new Date()): IssueNotice | null {
  const issue = (value: Partial<IssueNotice> & Pick<IssueNotice, 'title' | 'detail'>): IssueNotice => ({
    key: step.kind, kind: 'issue', importance: 'high', date: '', label: 'Carteira', target: { screen: 'issue' }, is_read: true, ...value,
  })
  switch (step.kind) {
    case 'sales': return issue({
      event_date: step.deadline,
      title: `Suas vendas de ${monthName(step.month, now)} tiveram ganho`,
      detail: [`Pela regra geral, o prazo de pagamento é ${formatDay(step.deadline, now)}. O cálculo do imposto é feito no ReVar, da Receita.`],
    })
    case 'unrecognized': {
      const [first] = step.items
      const more = step.items.length - 1
      return issue({
        label: first!.source_symbol,
        title: more ? `${step.items.length} ativos precisam de você` : 'Um ativo precisa de você',
        detail: [`Não reconhecemos o código ${first!.source_symbol}${more ? ` e mais ${more}` : ''}. Diga qual é o código atual para ele entrar na conta.`],
      })
    }
    case 'split': {
      const [first] = step.items
      const many = step.items.length > 1
      return issue({
        label: first!.symbol,
        title: many ? `O valor de ${step.items.length} ativos pode estar errado` : `O valor de ${first!.symbol} pode estar errado`,
        detail: [`${first!.symbol} teve ${SPLIT_NOUN[first!.kind]} em ${formatDay(first!.ex_date, now)} que não está na sua carteira. O valor pode estar errado até você importar o arquivo da B3 de novo ou lançar o ajuste.`],
      })
    }
    case 'outdated': return issue({
      title: `Sua carteira mudou desde ${monthName(step.since, now)}?`,
      detail: ['Seu último lançamento tem mais de 45 dias.'],
    })
    default: return null
  }
}

const LIMIT = 3

/**
 * Até três itens: o que a API escolheu, as pendências da carteira e, por último, o que só informa.
 * As pendências chegam depois; por isso entram no fim, para nenhum botão mudar de lugar.
 */
export function seeNowList(fromApi: readonly Notice[], issues: readonly IssueNotice[]): Notice[] {
  const informs = (notice: Notice) => notice.kind === 'risk_change' || notice.key === 'outdated'
  const all = [...fromApi, ...issues]
  return [...all.filter(notice => !informs(notice)), ...all.filter(informs)].slice(0, LIMIT)
}
