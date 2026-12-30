import { describe, expect, it } from 'vitest'
import { dayLine, placeLabels } from '../../app/utils/day-line'

const wishes = (...xs: number[]) => xs.map(x => ({ x, width: 74 }))
const overlaps = (centers: number[], widths: number[]) => centers.some((center, i) => i > 0 && center - centers[i - 1]! < (widths[i]! + widths[i - 1]!) / 2)

/** Sorteio repetível. */
function randomizer(seed: number) {
  return () => {
    seed = (seed * 1103515245 + 12345) % 2147483648
    return seed / 2147483648
  }
}

describe('etiquetas', () => {
  it('sem vizinha perto, ficam em cima do ponto', () => {
    expect(placeLabels(wishes(200, 500, 900), 0, 1000)).toEqual([200, 500, 900])
  })
  it('juntas, se afastam o mesmo tanto para cada lado', () => {
    expect(placeLabels(wishes(500, 500), 0, 1000)).toEqual([457, 543])
    expect(placeLabels(wishes(400, 401, 402), 0, 1000)).toEqual([315, 401, 487])
  })
  it('na borda, empurram as vizinhas para dentro', () => {
    expect(placeLabels(wishes(5, 10), 0, 1000)).toEqual([37, 123])
    expect(placeLabels(wishes(990, 995), 0, 1000)).toEqual([877, 963])
  })
  it('lista vazia', () => expect(placeLabels([], 0, 1000)).toEqual([]))
})

describe('linha do dia', () => {
  const item = (symbol: string, change_pct: number) => ({ symbol, change_pct })
  it('ponto na variação exata, da menor à maior, com o zero entre as cores', () => {
    const line = dayLine({ market: [item('ALTA3', 5), item('BAIX3', -5)], mine: [], index: 0 }, 1256)
    expect(line.market.map(({ symbol, x }) => [symbol, x])).toEqual([['ALTA3', 1216], ['BAIX3', 168]])
    expect(line.zero).toBe(692)
    expect(line.index).toEqual({ x: 692, labelX: 692 })
  })
  it('dia só de alta, só de queda e sem variação nenhuma', () => {
    expect(dayLine({ market: [item('A', 1), item('B', 3)], mine: [], index: 2 }, 1256).zero).toBe(168)
    expect(dayLine({ market: [item('A', -1)], mine: [], index: null }, 1256)).toMatchObject({ zero: 1216, index: null })
    expect(dayLine({ market: [], mine: [item('A', 0)], index: 0 }, 1256).zero).toBe(692)
  })
  it('nenhuma etiqueta cobre a outra nem sai da linha, em qualquer dado e largura', () => {
    const random = randomizer(7)
    const broken: object[] = []
    for (let round = 0; round < 2000; round++) {
      const width = 1032 + Math.floor(random() * 225)
      // Escalas muito diferentes e muitos empates: é onde as etiquetas se encostam.
      const scale = [0, 0.01, 1, 12][round % 4]!
      const pct = () => Math.round((random() - 0.5) * 2 * scale * 100) / 100
      const spike = round % 5 === 0 ? 90 : 0
      const market = Array.from({ length: 8 }, (_, i) => item(`M${i}`, pct() + (i ? 0 : spike)))
      const mine = Array.from({ length: Math.floor(random() * 7) }, (_, i) => item(`P${i}`, pct()))
      const line = dayLine({ market, mine, index: pct() }, width)

      const top = [...line.market.map(m => ({ x: m.x, at: m.labelX, width: 74 })), { x: line.index!.x, at: line.index!.labelX, width: 150 }].sort((a, b) => a.at - b.at)
      const bottom = line.mine.map(m => ({ x: m.x, at: m.labelX, width: 74 })).sort((a, b) => a.at - b.at)
      for (const row of [top, bottom]) {
        const ok = !overlaps(row.map(r => r.at), row.map(r => r.width))
          // A ordem das etiquetas é a dos pontos.
          && row.every((r, i) => !i || r.x >= row[i - 1]!.x)
          && row.every(r => r.at - r.width / 2 >= 128 - 1e-6 && r.at + r.width / 2 <= width + 1e-6)
        if (!ok) broken.push(row)
      }
    }
    expect(broken).toEqual([])
  })
})
