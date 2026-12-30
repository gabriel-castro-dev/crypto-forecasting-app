import type { ImportPaperLine, ImportPreview, Resolution } from '~/types/portfolio'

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

/** Os arquivos vão de novo em cada pedido: o servidor lê e descarta, nunca guarda. */
export function importForm(files: readonly File[], resolutions: readonly Resolution[]): FormData {
  const form = new FormData()
  for (const file of files) form.append('files', file, file.name)
  if (resolutions.length) form.append('resolutions', JSON.stringify(resolutions))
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
  if (newEntries(preview) || newInFunds(preview)) return 'import'
  if (preview.unrecognized) return 'later'
  return preview.files.some(file => file.report_type === 'position') ? 'check' : 'nothing'
}

/** Movimentos de fundos que entram; um saldo mais novo, sozinho, também vale salvar. */
export function newInFunds(preview: ImportPreview): number {
  return (preview.funds ?? []).reduce((sum, fund) => sum + (fund.new || (fund.is_new_balance ? 1 : 0)), 0)
}

export function countOf(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`
}
