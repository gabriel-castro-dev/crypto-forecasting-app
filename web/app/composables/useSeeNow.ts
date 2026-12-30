import { useLocalStorage } from '@vueuse/core'
import { noticeLink, type Notice } from '~/utils/notifications'
import { OUTDATED_AFTER_DAYS, pendingSteps } from '~/utils/next-step'
import { issueNotice, seeNowList } from '~/utils/see-now'
import { SPLITS_SETTLED_KEY } from '~/utils/splits'

export interface SeeNowItem {
  notice: Notice
  actions: { label: string, to?: string, onClick: (event: MouseEvent) => void }[]
}

/**
 * "Para ver agora": o que a API já escolheu para o sino mais as pendências que só o `/summary`
 * conhece (vendas com prazo, código não reconhecido, desdobramento, carteira sem lançamento novo).
 */
export function useSeeNow() {
  const { source, groups } = useNotifications()
  const { current, open } = useRealPortfolio()
  const portfolio = usePortfolioSummary({ background: true })
  const { id: accountId } = useAccount()
  const unchanged = useLocalStorage(UNCHANGED_KEY, { sub: '', until: '' })
  const { resolvedMonth, resolve } = useSalesResolved()
  const { items: splitsSettled } = useDeviceList(SPLITS_SETTLED_KEY)

  const steps = computed(() => pendingSteps({
    summary: portfolio.data.value?.summary ?? null,
    unchangedUntil: unchanged.value.sub === accountId.value ? unchanged.value.until : null,
    salesResolved: resolvedMonth.value,
    splitsSettled: splitsSettled.value,
  }))

  /** Aviso de outra carteira: abre a carteira dele, e não a tela com os papéis desta. */
  async function openOther(event: MouseEvent, notice: Notice, to: string) {
    const other = 'portfolio_id' in notice.target ? notice.target.portfolio_id : null
    if (!other || event.ctrlKey || event.metaKey || other === (await current())?.id) return
    open(other, to)
  }

  function actionsOf(notice: Notice): SeeNowItem['actions'] {
    const link = (label: string, to: string) => ({ label, to, onClick: (event: MouseEvent) => void openOther(event, notice, to) })
    if (notice.kind === 'issue') {
      const step = steps.value.find(({ kind }) => kind === notice.key)
      switch (step?.kind) {
        case 'sales': return [link('Ver vendas', `/carteira?aba=imposto&mes=${step.month}`), { label: 'Já resolvi', onClick: () => resolve(step.month) }]
        case 'unrecognized': return [link('Responder', '/carteira/conferir')]
        case 'split': return [link('Conferir', '/carteira/conferir'), link('Importar da B3', '/carteira/importar')]
        case 'outdated': return [link('Atualizar', '/carteira/importar'), { label: 'Não mudou', onClick: hideOutdated }]
        default: return []
      }
    }
    const to = noticeLink(notice)?.to
    if (typeof to !== 'string') return []
    switch (notice.kind) {
      case 'order_answer': return to === '/ordens' ? [link('Ver ordens', to)] : [link('Já executei', `${to}/executada`), link('Ver ordem', to)]
      case 'quantity_difference': return [link('Conferir', to)]
      case 'maturity': return [link(paperLabel(notice.title), to)]
      case 'missing_rate': return [link(notice.title.endsWith('papéis') ? 'Informar taxas' : 'Informar a taxa', to)]
      default: return []
    }
  }

  function hideOutdated() {
    unchanged.value = { sub: accountId.value ?? '', until: new Date(Date.now() + OUTDATED_AFTER_DAYS * 86_400_000).toISOString() }
  }

  return {
    /** Falso até os avisos chegarem: a tela guarda o lugar em vez de mudar depois. */
    ready: computed(() => source.phase.value !== 'loading'),
    items: computed<SeeNowItem[]>(() => seeNowList(groups.value.now, steps.value.flatMap(step => issueNotice(step) ?? []))
      .map(notice => ({ notice, actions: actionsOf(notice) }))),
  }
}

/** "Ver a LCI", "Ver o CDB"; nome que não começa pelo tipo fica "Ver o papel". */
function paperLabel(title: string): string {
  const kind = title.split(' ')[0] ?? ''
  if (['LCI', 'LCA', 'LIG', 'LC', 'LF'].includes(kind)) return `Ver a ${kind}`
  return kind === 'CDB' ? 'Ver o CDB' : 'Ver o papel'
}
