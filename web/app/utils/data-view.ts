import type { ApiError } from './api-errors'

/** Situação de um `useAsyncData`. */
export type AsyncStatus = 'idle' | 'pending' | 'success' | 'error'
export type DataPhase = 'loading' | 'ready' | 'missing' | 'unavailable' | 'error'

export interface DataView<T> {
  phase: DataPhase
  data: T | null
  /** De onde veio o que está na tela. */
  source: 'current' | 'copy' | 'previous' | null
  /** Há dado na tela e outro a caminho. */
  updating: boolean
  /** Há dado na tela, mas a última tentativa falhou. */
  updateFailed: boolean
}

/** Decide o que um bloco mostra (Design.md, seção 9). */
export function resolveDataView<T>(input: {
  status: AsyncStatus
  error: ApiError | null
  /** Dado desta chave. */
  current: T | null
  /** Cópia do aparelho, desta chave. */
  copy: T | null
  /** Dado da chave anterior, ao trocar período ou filtro. */
  previous: T | null
}): DataView<T> {
  const { status, error } = input
  const failed = status === 'error'
  const none = { data: null, source: null, updating: false, updateFailed: false }

  // A API respondeu que não há dado: a cópia velha não vale mais.
  if (failed && error?.status === 404) return { ...none, phase: 'missing' }
  if (failed && error?.kind === 'unavailable') return { ...none, phase: 'unavailable' }

  const kept = input.current ?? input.copy
  if (kept !== null) {
    return { phase: 'ready', data: kept, source: input.current !== null ? 'current' : 'copy', updating: !failed && status !== 'success', updateFailed: failed }
  }
  if (failed) return { ...none, phase: 'error' }
  if (status === 'success') return { ...none, phase: 'missing' }
  if (input.previous !== null) return { phase: 'ready', data: input.previous, source: 'previous', updating: true, updateFailed: false }
  return { ...none, phase: 'loading' }
}
