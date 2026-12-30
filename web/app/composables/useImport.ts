import type { ImportPreview, ImportResult, ReportType } from '~/types/portfolio'
import { messageOf, unwrapApiError } from '~/utils/api-errors'
import { checkFiles, importForm, mergeFiles, REPORTS, sentFiles, toResolutions, type RefusedFile } from '~/utils/import-files'

export interface ImportProblem { title: string, detail: string }

/** Em 503 o problema não é o arquivo, e a mensagem diz isso. */
function problemOf(title: string, error: unknown): ImportProblem {
  return unwrapApiError(error)?.kind === 'unavailable'
    ? { title: 'O envio ainda não está disponível', detail: 'O problema não é o seu arquivo. Tente de novo mais tarde.' }
    : { title, detail: messageOf(error) }
}

/**
 * Envio de arquivos: ler, responder o que falta e salvar. Os arquivos ficam só na memória da página
 * e vão de novo ao salvar, porque o servidor lê e descarta. Nada é gravado antes de `save`.
 */
export function useImport() {
  const api = useApi()
  const { ensure } = useRealPortfolio()
  const portfolioChanged = usePortfolioChanged()
  const lastImport = useLastImport()

  const files = shallowRef<File[]>([])
  const preview = shallowRef<ImportPreview | null>(null)
  const refused = shallowRef<RefusedFile[]>([])
  /** Código do arquivo → código atual, conforme a pessoa responde. */
  const answers = ref<Record<string, string>>({})
  /** Nome do fundo no extrato → CNPJ. `null`: nenhum dos que mostramos. */
  const fundAnswers = ref<Record<string, string | null>>({})
  const busy = ref<'reading' | 'saving' | null>(null)
  const problem = ref<ImportProblem | null>(null)

  const sent = computed(() => sentFiles(preview.value))
  const hasAll = computed(() => REPORTS.every(type => sent.value[type].length))

  async function post<T>(path: '/preview' | '', portfolioId: string, waiting: readonly string[] = []): Promise<T> {
    const funds = Object.entries(fundAnswers.value).flatMap(([fund_name, cnpj]) => (cnpj ? [{ fund_name, cnpj }] : []))
    // O tipo gerado descreve arquivo como texto; quem envia é o FormData do navegador.
    const body = importForm(files.value, toResolutions(answers.value, waiting), funds) as never
    const init = { params: { path: { portfolio_id: portfolioId } }, body }
    return (path
      ? await api.post('/api/v1/portfolios/{portfolio_id}/imports/preview', init)
      : await api.post('/api/v1/portfolios/{portfolio_id}/imports', init)) as T
  }

  async function read() {
    const answer = await post<ImportPreview>('/preview', await ensure())
    const errors = answer.files.filter(file => file.error)
    // A API recusa o envio inteiro por um arquivo ruim: ele sai da lista e o resto segue.
    refused.value = [...refused.value, ...errors.map(file => ({ name: file.file_name, reason: file.error ?? '' }))]
    const bad = new Set(errors.map(file => file.file_name))
    files.value = files.value.filter(file => !bad.has(file.name))
    // Os números da resposta podem contar o arquivo recusado: sem ele, pergunta de novo.
    preview.value = bad.size && files.value.length ? await post<ImportPreview>('/preview', await ensure()) : files.value.length ? answer : null
  }

  /** Junta aos que já foram lidos. `replace` tira antes os daquele cartão. */
  async function add(chosen: File[], replace?: ReportType) {
    const before = files.value
    const beforePreview = preview.value
    const leaving = new Set(replace ? sent.value[replace] : [])
    const checked = checkFiles(mergeFiles(before.filter(file => !leaving.has(file.name)), chosen))
    refused.value = checked.refused
    problem.value = checked.problem ? { title: 'São arquivos demais', detail: checked.problem } : null
    // Nada do que foi escolhido serve: o que já estava lido continua.
    if (problem.value || !checked.accepted.some(file => chosen.includes(file))) return
    files.value = checked.accepted
    busy.value = 'reading'
    try {
      await read()
    } catch (error) {
      files.value = before
      preview.value = beforePreview
      problem.value = problemOf('Não conseguimos ler os arquivos', error)
    } finally {
      busy.value = null
    }
  }

  async function answerCode(source: string, symbol: string) {
    const before = answers.value
    answers.value = { ...before, [source]: symbol }
    busy.value = 'reading'
    problem.value = null
    try {
      await read()
    } catch (error) {
      answers.value = before
      problem.value = problemOf(`Não conseguimos trocar ${source} por ${symbol}`, error)
    } finally {
      busy.value = null
    }
  }

  async function save(): Promise<ImportResult | null> {
    busy.value = 'saving'
    problem.value = null
    try {
      const id = await ensure()
      const result = await post<ImportResult>('', id, (preview.value?.unrecognized_symbols ?? []).map(item => item.source_symbol))
      lastImport.value = {
        portfolioId: id,
        batchId: result.batch_id ?? null,
        imported: result.imported + (result.fixed_income_imported ?? 0) + (result.fund_movements ?? 0),
      }
      await portfolioChanged()
      return result
    } catch (error) {
      problem.value = problemOf('Não conseguimos salvar', error)
      return null
    } finally {
      busy.value = null
    }
  }

  return { files, preview, refused, answers, fundAnswers, busy, problem, sent, hasAll, add, answerCode, save }
}

export type Import = ReturnType<typeof useImport>
