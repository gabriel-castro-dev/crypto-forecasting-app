import type { FundChoice, ImportPaperLine, ImportPreview, ReportType, Resolution } from '~/types/portfolio'

export const MAX_FILES = 10
const MAX_FILE_BYTES = 5 * 1024 * 1024
const MAX_PDF_BYTES = 2 * 1024 * 1024
const MAX_TOTAL_BYTES = 15 * 1024 * 1024

export interface RefusedFile { name: string, reason: string }

/** Recusa na hora o que a API recusaria, para a pessoa não esperar o envio. */
export function checkFiles<F extends { name: string, size: number }>(files: readonly F[]): { accepted: F[], refused: RefusedFile[], problem: string | null } {
  const accepted: F[] = []
  const refused: RefusedFile[] = []
  for (const file of files) {
    const isPdf = /\.pdf$/i.test(file.name)
    if (!isPdf && !/\.xlsx$/i.test(file.name)) {
      refused.push({ name: file.name, reason: `“${file.name}” não é Excel nem PDF. Envie o .xlsx da B3 ou o .pdf do extrato de fundos do Inter.` })
    } else if (isPdf && file.size > MAX_PDF_BYTES) {
      refused.push({ name: file.name, reason: `“${file.name}” passa de 2 MB. Baixe um período menor.` })
    } else if (file.size > MAX_FILE_BYTES) {
      refused.push({ name: file.name, reason: `“${file.name}” passa de 5 MB. Baixe períodos menores e envie todos juntos.` })
    } else {
      accepted.push(file)
    }
  }
  const total = accepted.reduce((sum, file) => sum + file.size, 0)
  const problem = accepted.length > MAX_FILES
    ? `Envie até ${MAX_FILES} arquivos por vez.`
    : total > MAX_TOTAL_BYTES ? 'Os arquivos passam de 15 MB juntos. Envie menos por vez.' : null
  return { accepted, refused, problem }
}

/** Junta aos que já estavam; com o mesmo nome, vale o mais novo. */
export function mergeFiles<F extends { name: string }>(current: readonly F[], chosen: readonly F[]): F[] {
  const names = new Set(chosen.map(file => file.name))
  return [...current.filter(file => !names.has(file.name)), ...chosen]
}

/** Os três arquivos, na ordem dos cartões. */
export const REPORTS: readonly ReportType[] = ['movements', 'position', 'funds']
const REPORT_NAME: Record<ReportType, string> = { movements: 'a Movimentação', position: 'a Posição', funds: 'o extrato de fundos' }

/** Nomes dos arquivos aceitos, por cartão. */
export function sentFiles(preview: ImportPreview | null): Record<ReportType, string[]> {
  const of = (type: ReportType) => (preview?.files ?? []).filter(file => file.report_type === type && !file.error).map(file => file.file_name)
  return { movements: of('movements'), position: of('position'), funds: of('funds') }
}

/** Título em cima dos cartões: diz só o que falta. */
export function missingTitle(sent: Record<ReportType, string[]>): string {
  const missing = REPORTS.filter(type => !sent[type].length)
  if (missing.length === REPORTS.length) return 'Onde baixar cada um'
  if (!missing.length) return 'Os três arquivos chegaram'
  return missing.length === 1 ? `Falta só ${REPORT_NAME[missing[0]!]}` : `Faltam ${missing.map(type => REPORT_NAME[type]).join(' e ')}`
}

/** Os arquivos vão de novo em cada pedido: o servidor lê e descarta, nunca guarda. */
export function importForm(files: readonly File[], resolutions: readonly Resolution[], funds: readonly FundChoice[] = []): FormData {
  const form = new FormData()
  for (const file of files) form.append('files', file, file.name)
  if (resolutions.length) form.append('resolutions', JSON.stringify(resolutions))
  if (funds.length) form.append('fund_choices', JSON.stringify(funds))
  return form
}

/** Código do arquivo → código atual, para os que a pessoa respondeu; `later` para os outros. */
export function toResolutions(answers: Readonly<Record<string, string>>, waiting: readonly string[] = []): Resolution[] {
  return [
    ...Object.entries(answers).map(([source_symbol, symbol]) => ({ source_symbol, symbol, later: false })),
    ...waiting.filter(source => !answers[source]).map(source_symbol => ({ source_symbol, later: true })),
  ]
}

export const PAPER_MOVEMENT_LABELS: Record<ImportPaperLine['kind'], string> = {
  application: 'Aplicação',
  opening: 'Papel que você tem',
  redemption: 'Resgate',
  sale: 'Venda',
  interest: 'Juros recebidos',
}

/** Lançamentos novos: os da bolsa e os da renda fixa. */
export function newEntries(preview: ImportPreview): number {
  return preview.new + (preview.fixed_income?.new ?? 0)
}

/** O que ficou de fora de propósito, somando os arquivos por motivo. */
export function leftOutReasons(preview: ImportPreview): { reason: string, count: number }[] {
  const counts = new Map<string, number>()
  for (const { reason, count } of preview.files.flatMap(file => file.left_out ?? [])) {
    counts.set(reason, (counts.get(reason) ?? 0) + count)
  }
  return [...counts].map(([reason, count]) => ({ reason, count }))
}

export type ImportAction = 'import' | 'check' | 'later' | 'nothing'

/**
 * O que o botão principal faz. Sem lançamento novo, a Posição ainda serve para conferir
 * quantidades, e código sem ativo ainda precisa ser guardado para depois.
 */
export function importAction(preview: ImportPreview): ImportAction {
  // Valor de renda fixa que veio na Posição também é novidade, mesmo sem lançamento novo.
  if (newEntries(preview) || newInFunds(preview) || preview.fixed_income?.reported) return 'import'
  if (preview.unrecognized) return 'later'
  return preview.files.some(file => file.report_type === 'position') ? 'check' : 'nothing'
}

export interface ImportPart { key: 'exchange' | 'fixed_income' | 'fund', title: string, detail: string }

/** "O que entra na carteira": uma linha por classe que veio, também quando nada nela é novo. */
export function importParts(preview: ImportPreview): ImportPart[] {
  const parts: ImportPart[] = []
  if (preview.new || preview.existing) {
    parts.push({ key: 'exchange', title: 'Ações, FIIs, ETFs e BDRs', detail: preview.new ? countOf(preview.new, 'lançamento novo', 'lançamentos novos') : 'Tudo já estava na carteira' })
  }
  const papers = preview.fixed_income
  if (papers && (papers.new || papers.existing || papers.reported)) {
    const entries = papers.new ? countOf(papers.new, 'lançamento novo', 'lançamentos novos') : ''
    const values = papers.reported ? `valor de ${countOf(papers.reported, 'papel', 'papéis')}` : ''
    const detail = [entries, values].filter(Boolean).join(' e ')
    parts.push({ key: 'fixed_income', title: 'Renda fixa', detail: detail ? detail.charAt(0).toUpperCase() + detail.slice(1) : 'Tudo já estava na carteira' })
  }
  const funds = preview.funds ?? []
  if (funds.length) {
    const entries = funds.reduce((sum, fund) => sum + fund.new, 0)
    const news = entries ? countOf(entries, 'movimento novo', 'movimentos novos') : funds.some(fund => fund.is_new_balance) ? 'saldo mais novo' : 'tudo já estava na carteira'
    parts.push({ key: 'fund', title: 'Fundos', detail: `${countOf(funds.length, 'fundo', 'fundos')}, ${news}` })
  }
  return parts
}

/** Lançamentos que já estavam na carteira, das três classes. */
export function alreadyThere(preview: ImportPreview): number {
  return preview.existing + (preview.fixed_income?.existing ?? 0) + (preview.funds ?? []).reduce((sum, fund) => sum + fund.existing, 0)
}

/** Movimentos de fundos que entram; um saldo mais novo, sozinho, também vale salvar. */
export function newInFunds(preview: ImportPreview): number {
  return (preview.funds ?? []).reduce((sum, fund) => sum + (fund.new || (fund.is_new_balance ? 1 : 0)), 0)
}

export function countOf(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`
}
