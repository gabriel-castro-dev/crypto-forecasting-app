import { describe, expect, it } from 'vitest'
import { halfWidths, monthBars } from '../../app/utils/bars'
import { columnTemplates } from '../../app/utils/grouped-table'

describe('barras por mês', () => {
  it('cabem na altura, com o número de cada lado', () => {
    const { zero, bars } = monthBars([{ month: '2026-11', value: -100 }, { month: '2026-12-29', value: 300 }], 196)
    expect(bars.map(bar => bar.label)).toEqual(['nov', 'dez'])
    expect(zero).toBeCloseTo(22 + 150 * 0.75)
    expect(bars[1]).toMatchObject({ falls: false, top: 22 })
    expect(bars[0]!.top + bars[0]!.height).toBeLessThanOrEqual(196 - 22)
  })
  it('mês antes da carteira não tem barra; valor pequeno ainda aparece', () => {
    const { bars } = monthBars([{ month: '2026-01', value: null }, { month: '2026-02', value: 1 }, { month: '2026-03', value: 10_000 }], 200)
    expect(bars.map(bar => bar.height)).toEqual([0, 3, 178])
  })
  it('tudo zero: linha do zero embaixo, sem dividir por zero', () => {
    expect(monthBars([{ month: '2026-01', value: 0 }], 100).zero).toBe(100)
    expect(halfWidths([0, 0])).toEqual([0, 0])
  })
  it('a maior barra ocupa metade da largura', () => {
    expect(halfWidths([50, -100])).toEqual([25, 50])
  })
})

it('tabela agrupada: coluna opcional some só na grade estreita', () => {
  expect(columnTemplates([{ key: 'a', label: 'A', widths: [100, 80, 60], optional: true }, { key: 'b', label: 'B', widths: [50, 40, 30] }])).toEqual({
    '--cols-big': 'minmax(0, 3.4fr) minmax(6.25rem, 1fr) minmax(3.125rem, 0.5fr)',
    '--cols-wide': 'minmax(0, 1fr) 6.25rem 3.125rem',
    '--cols-medium': 'minmax(0, 1fr) 5rem 2.5rem',
    '--cols-small': 'minmax(0, 1fr) 2.5rem',
    '--cols-compact': 'minmax(0, 1fr) 3.75rem 1.875rem',
  })
})
