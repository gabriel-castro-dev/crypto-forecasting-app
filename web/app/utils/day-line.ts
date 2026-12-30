/** Posições da linha do dia: do vermelho ao verde, com o zero no meio dos dois. */

/** Onde a linha começa: à esquerda ficam os nomes das duas fileiras. */
const START = 128
/** Da ponta da linha ao primeiro e ao último ponto: cabe meia etiqueta. */
const END_GAP = 40
const LABEL = 74
const INDEX_LABEL = 150
const GAP = 12

export interface LabelWish {
  /** Onde o ponto está. */
  x: number
  width: number
  /** Quanto custa afastar: a do Ibovespa fica em cima do sol. */
  weight?: number
}

/**
 * Centro de cada etiqueta. Cada uma se afasta do ponto só o bastante para não cobrir a vizinha, sem
 * trocar a ordem e sem sair de `from` a `to`. Recebe da esquerda para a direita.
 *
 * Descontado o espaço que as anteriores ocupam, a ordem vira "não decrescente", e o menor
 * afastamento total é a média de cada grupo que se encosta (regressão isotônica).
 */
export function placeLabels(wishes: readonly LabelWish[], from: number, to: number, gap = GAP): number[] {
  if (!wishes.length) return []
  const offsets = [0]
  for (let i = 1; i < wishes.length; i++) offsets.push(offsets[i - 1]! + (wishes[i - 1]!.width + wishes[i]!.width) / 2 + gap)

  const groups: { mean: number, weight: number, size: number }[] = []
  wishes.forEach(({ x, weight = 1 }, i) => {
    let group = { mean: x - offsets[i]!, weight, size: 1 }
    while (groups.length && groups.at(-1)!.mean > group.mean) {
      const before = groups.pop()!
      const total = before.weight + group.weight
      group = { mean: (before.mean * before.weight + group.mean * group.weight) / total, weight: total, size: before.size + group.size }
    }
    groups.push(group)
  })

  const first = from + wishes[0]!.width / 2
  const last = to - wishes.at(-1)!.width / 2 - offsets.at(-1)!
  const spots = groups.flatMap(({ mean, size }) => Array<number>(size).fill(mean))
  // Se não couber tudo, a ordem e o espaço entre elas valem mais que a borda.
  return spots.map((spot, i) => Math.max(first, Math.min(last, spot)) + offsets[i]!)
}

interface Mover {
  symbol: string
  change_pct: number
}
export type Placed<T> = T & { x: number, labelX: number }

export interface DayLine<T extends Mover, M extends Mover> {
  start: number
  /** Onde o vermelho encontra o verde. */
  zero: number
  market: Placed<T>[]
  mine: Placed<M>[]
  index: { x: number, labelX: number } | null
}

/** `width` em px. As duas listas saem da maior alta à maior queda, como o leitor de tela as lê. */
export function dayLine<T extends Mover, M extends Mover>(
  input: { market: readonly T[], mine: readonly M[], index: number | null },
  width: number,
): DayLine<T, M> {
  const values = [0, ...input.market.map(item => item.change_pct), ...input.mine.map(item => item.change_pct), input.index ?? 0]
  const [min, max] = [Math.min(...values), Math.max(...values)]
  const [left, right] = [START + END_GAP, width - END_GAP]
  const at = (pct: number) => (max === min ? (left + right) / 2 : left + (pct - min) / (max - min) * (right - left))

  const INDEX = Symbol('índice')
  function row<R extends Mover>(items: readonly R[], index: number | null) {
    const entries: { pct: number, item: R | typeof INDEX }[] = items.map(item => ({ pct: item.change_pct, item }))
    if (index !== null) entries.push({ pct: index, item: INDEX })
    entries.sort((a, b) => a.pct - b.pct)
    const wishes = entries.map(({ pct, item }) => (item === INDEX
      ? { x: at(pct), width: INDEX_LABEL, weight: 100 }
      : { x: at(pct), width: LABEL }))
    const centers = placeLabels(wishes, START, width)
    const placed: Placed<R>[] = []
    let sun: DayLine<T, M>['index'] = null
    entries.forEach(({ item }, i) => {
      const spot = { x: wishes[i]!.x, labelX: centers[i]! }
      if (item === INDEX) sun = spot
      else placed.unshift({ ...(item as R), ...spot })
    })
    return { placed, sun: sun as DayLine<T, M>['index'] }
  }

  const market = row(input.market, input.index)
  return { start: START, zero: at(0), market: market.placed, mine: row(input.mine, null).placed, index: market.sun }
}
