import { describe, expect, it } from 'vitest'
import { networkError, normalizeApiError } from '../../app/utils/api-errors'
import { resolveDataView } from '../../app/utils/data-view'

const empty = { error: null, current: null, copy: null, previous: null }

describe('resolveDataView', () => {
  it('carregando, sem nada guardado', () => {
    expect(resolveDataView({ ...empty, status: 'pending' }).phase).toBe('loading')
  })
  it('abre com a cópia enquanto a API não responde e a mantém se falhar', () => {
    expect(resolveDataView({ ...empty, status: 'pending', copy: 1 })).toMatchObject({ phase: 'ready', data: 1, source: 'copy', updating: true })
    expect(resolveDataView({ ...empty, status: 'error', error: networkError(), copy: 1 })).toMatchObject({ phase: 'ready', source: 'copy', updateFailed: true })
  })
  it('dado novo vence a cópia', () => {
    expect(resolveDataView({ ...empty, status: 'success', current: 2, copy: 1 })).toMatchObject({ data: 2, source: 'current', updating: false })
  })
  it('404 e 503 com detalhe não mostram cópia velha', () => {
    expect(resolveDataView({ ...empty, status: 'error', error: normalizeApiError(404, null), copy: 1 }).phase).toBe('missing')
    expect(resolveDataView({ ...empty, status: 'error', error: normalizeApiError(503, { detail: 'x' }), copy: 1 }).phase).toBe('unavailable')
  })
  it('dado de outro filtro só aparece enquanto o novo carrega', () => {
    expect(resolveDataView({ ...empty, status: 'pending', previous: 1 })).toMatchObject({ phase: 'ready', source: 'previous' })
    expect(resolveDataView({ ...empty, status: 'error', error: networkError(), previous: 1 }).phase).toBe('error')
  })
  it('resposta vazia é "não existe"', () => {
    expect(resolveDataView({ ...empty, status: 'success' }).phase).toBe('missing')
  })
})
