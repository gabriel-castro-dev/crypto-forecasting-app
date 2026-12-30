/**
 * Cópia da última resposta boa, guardada no aparelho (Design.md, seção 9).
 * A chave leva o `sub` da pessoa: uma nunca lê a cópia da outra.
 */
const PREFIX = 'ic:copy:v1:'
const MAX_AGE_MS = 30 * 86_400_000

export interface LocalCopy<T> {
  data: T
  /** Data dos preços, quando a tela tem uma. */
  dataDate: string | null
  /** Quando a pessoa viu estes valores (ISO). */
  seenAt: string
}

const keyOf = (sub: string, key: string) => `${PREFIX}${sub}:${key}`

export function readCopy<T>(storage: Storage, sub: string, key: string, now = Date.now()): LocalCopy<T> | null {
  const raw = storage.getItem(keyOf(sub, key))
  if (!raw) return null
  try {
    const copy = JSON.parse(raw) as LocalCopy<T>
    if (now - Date.parse(copy.seenAt) < MAX_AGE_MS && copy.data != null) return copy
  } catch {
    // Conteúdo estragado: cai na remoção abaixo.
  }
  storage.removeItem(keyOf(sub, key))
  return null
}

export function writeCopy<T>(storage: Storage, sub: string, key: string, copy: LocalCopy<T>): void {
  try {
    storage.setItem(keyOf(sub, key), JSON.stringify(copy))
  } catch {
    // Sem espaço no aparelho: a tela funciona igual, só não abre com a cópia.
  }
}

/** Apaga todas as cópias, menos as de `keepSub`. */
export function clearCopies(storage: Storage, keepSub: string | null = null): void {
  for (const key of Object.keys(storage)) {
    if (!key.startsWith(PREFIX)) continue
    if (keepSub && key.startsWith(`${PREFIX}${keepSub}:`)) continue
    storage.removeItem(key)
  }
}

/** Apaga as cópias de uma tela depois de mudar o que ela mostra: o valor velho não pode reaparecer. */
export function dropCopies(storage: Storage, sub: string, prefix: string): void {
  for (const key of Object.keys(storage)) {
    if (key.startsWith(keyOf(sub, prefix))) storage.removeItem(key)
  }
}
