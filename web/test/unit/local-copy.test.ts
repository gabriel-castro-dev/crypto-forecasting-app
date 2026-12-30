import { beforeEach, describe, expect, it } from 'vitest'
import { clearCopies, readCopy, writeCopy } from '../../app/utils/local-copy'

/** Storage mínimo: as chaves são propriedades enumeráveis, como no navegador. */
function fakeStorage(): Storage {
  const methods = {
    getItem(key: string) {
      return (this as unknown as Record<string, string>)[key] ?? null
    },
    setItem(key: string, value: string) {
      (this as unknown as Record<string, string>)[key] = value
    },
    removeItem(key: string) {
      Reflect.deleteProperty(this, key)
    },
  }
  return Object.create(methods) as Storage
}

const seenAt = '2026-12-29T12:12:00.000Z'
const soon = Date.parse('2026-12-30T12:00:00Z')

describe('cópia no aparelho', () => {
  let storage: Storage
  beforeEach(() => {
    storage = fakeStorage()
    writeCopy(storage, 'ana', 'summary', { data: { total: 10 }, dataDate: '2026-12-28', seenAt })
  })

  it('devolve a cópia da própria pessoa', () => {
    expect(readCopy(storage, 'ana', 'summary', soon)).toEqual({ data: { total: 10 }, dataDate: '2026-12-28', seenAt })
  })
  it('nunca devolve a de outra', () => {
    expect(readCopy(storage, 'bia', 'summary', soon)).toBeNull()
  })
  it('vence em 30 dias e some do aparelho', () => {
    expect(readCopy(storage, 'ana', 'summary', Date.parse('2027-01-29T12:12:00Z'))).toBeNull()
    expect(Object.keys(storage)).toEqual([])
  })
  it('ignora conteúdo estragado', () => {
    storage.setItem('ic:copy:v1:ana:summary', '{')
    expect(readCopy(storage, 'ana', 'summary', soon)).toBeNull()
  })
  it('limpa as outras pessoas, ou todas ao sair, sem mexer no resto', () => {
    writeCopy(storage, 'bia', 'summary', { data: 1, dataDate: null, seenAt })
    storage.setItem('ic-theme', 'dark')
    clearCopies(storage, 'ana')
    expect(Object.keys(storage).sort()).toEqual(['ic-theme', 'ic:copy:v1:ana:summary'])
    clearCopies(storage)
    expect(Object.keys(storage)).toEqual(['ic-theme'])
  })
})
