import { describe, expect, it } from 'vitest'
import type { Projection, WealthMonth } from '../../app/types/portfolio'
import { axisText, chartLabel, endLabels, moneyWriter, pastMonths, pointRows, pointTitle, projectionNote, valueScale, wealthChart, wealthChartTitle, wealthRanges } from '../../app/utils/wealth-chart'
import { smallWealth, wealth } from '../e2e/home-data'

const now = new Date('2026-12-30T17:00:00Z')
const plain = (text: string) => text.replaceAll('\u00a0', ' ')
const months = pastMonths(wealth, 12)
const ranges = wealthRanges(wealth.projections)
const draw = (over: Partial<Parameters<typeof wealthChart>[0]> = {}) => wealthChart({ months, ranges, width: 830, height: 380, now, ...over })!
const numbers = (path: string) => path.match(/-?\d+(\.\d+)?/g)!.map(Number)

describe('escala', () => {
  it('começa no primeiro valor redondo abaixo do menor ponto', () => {
    expect(valueScale([60500, 92410]).ticks).toEqual([60000, 70000, 80000, 90000])
    expect(valueScale([678, 13869]).ticks).toEqual([0, 5000, 10000])
    expect(valueScale([1_020_000, 1_310_000]).ticks.map(value => axisText(value, 100_000))).toEqual(['1 mi', '1,1 mi', '1,2 mi', '1,3 mi'])
  })
  it('serve de R$ 80 a milhões, sempre com 3 a 7 linhas e todos os pontos dentro', () => {
    for (const size of [80, 950, 4200, 13_297, 86_370, 734_000, 12_500_000]) {
      for (const spread of [0, 0.001, 0.08, 0.6, 1]) {
        const values = [size * (1 - spread), size]
        const { low, high, ticks } = valueScale(values)
        expect(low).toBeLessThanOrEqual(values[0]!)
        expect(high).toBeGreaterThanOrEqual(size)
        expect(ticks.length).toBeGreaterThanOrEqual(3)
        expect(ticks.length).toBeLessThanOrEqual(7)
      }
    }
  })
  it('carteira parada não vira montanha, e quem tirou mais do que colocou aparece', () => {
    const flat = valueScale([1000, 1001])
    expect(1 / (flat.high - flat.low)).toBeLessThan(0.03)
    expect(valueScale([-2000, 3000]).low).toBeLessThanOrEqual(-2000)
    expect(valueScale([0]).ticks.length).toBeGreaterThan(1)
  })
  it('escreve curto só em carteira grande e quando os três continuam diferentes', () => {
    const write = (values: number[]) => values.map(value => plain(moneyWriter(values)(value)))
    expect(write([82490, 88090, 92410])).toEqual(['R$ 82,5 mil', 'R$ 88,1 mil', 'R$ 92,4 mil'])
    expect(write([13102, 13486, 13869])).toEqual(['R$ 13.102', 'R$ 13.486', 'R$ 13.869'])
    expect(write([86370, 86390])).toEqual(['R$ 86.370', 'R$ 86.390'])
    expect(write([1_204_000, 1_310_000])).toEqual(['R$ 1,20 mi', 'R$ 1,31 mi'])
    expect(write([80.5, 91.25])).toEqual(['R$ 80,50', 'R$ 91,25'])
    expect([axisText(0, 5000), axisText(12_500, 500), axisText(12_250, 250), axisText(90_000, 10_000), axisText(500, 100), axisText(1025, 25)]).toEqual(['0', '12,5 mil', '12,25 mil', '90 mil', '500', '1.025'])
  })
})

describe('desenho', () => {
  it('a faixa sai do sol e passa pelos pontos de 1 e de 3 meses', () => {
    const chart = draw()
    const upper = numbers(chart.range!.upper)
    expect(upper.slice(0, 2)).toEqual([chart.sun.x, chart.sun.y].map(value => Number(value.toFixed(1))))
    const scaled = (value: number) => chart.sun.y + (86370.14 - value) * (chart.ticks[0]!.y - chart.ticks[1]!.y) / 10_000
    expect(upper.at(-1)).toBeCloseTo(scaled(92410), 0)
    expect(upper[33]).toBeCloseTo(scaled(89280), 0)
    // Abre depressa no começo, como a raiz do tempo.
    const lower = numbers(chart.range!.lower)
    const half = 2 * 11
    expect((lower[half + 1]! - upper[half + 1]!) / (lower[33]! - upper[33]!)).toBeGreaterThan(0.6)
  })
  it('tudo cabe na área e nada se sobrepõe, em qualquer largura', () => {
    for (const width of [288, 328, 358, 600, 830, 1256]) {
      for (const [list, area] of [[months, ranges], [pastMonths(wealth, 6), ranges], [months, []], [pastMonths(smallWealth, 12), wealthRanges(smallWealth.projections)]] as const) {
        const chart = draw({ width, months: list, ranges: area, height: width < 560 ? 236 : 380 })
        for (const point of chart.points) {
          expect(point.x).toBeGreaterThanOrEqual(chart.area.left)
          expect(point.x).toBeLessThanOrEqual(width)
          expect(point.y).toBeGreaterThanOrEqual(chart.area.top - 1)
          expect(point.y).toBeLessThanOrEqual(chart.area.bottom + 1)
        }
        chart.dates.slice(1).forEach((date, i) => expect(date.x - chart.dates[i]!.x).toBeGreaterThanOrEqual(37))
        expect(chart.dates.filter(date => date.isToday)).toHaveLength(1)
        if (chart.endLabels) {
          expect(chart.endLabels.middle - chart.endLabels.upper).toBeGreaterThanOrEqual(44)
          expect(chart.endLabels.lower - chart.endLabels.middle).toBeGreaterThanOrEqual(44)
          expect(chart.endLabels.upper).toBeGreaterThanOrEqual(20)
        }
      }
    }
  })
  it('um mês só: o sol e a faixa, sem linha do passado', () => {
    const chart = draw({ months: months.slice(-1) })
    expect([chart.ownLine, chart.investedLine, chart.earnedArea, chart.dots.length]).toEqual(['', '', '', 0])
    expect(chart.range).not.toBeNull()
    expect(wealthChart({ months: [], ranges, width: 300, height: 200 })).toBeNull()
  })
  it('o ponteiro encontra o ponto mais perto, também na faixa', () => {
    const chart = draw()
    expect([chart.indexAt(0), chart.indexAt(chart.sun.x + 3), chart.indexAt(830)]).toEqual([0, 11, 13])
  })
})

describe('textos', () => {
  it('título, rótulos da ponta e nome para o leitor de tela', () => {
    expect([wealthChartTitle(ranges), wealthChartTitle(ranges.slice(0, 1)), wealthChartTitle([])]).toEqual(['Para onde pode ir em 3 meses', 'Para onde pode ir em 1 mês', 'Como sua carteira chegou até aqui'])
    expect(endLabels(ranges).map(end => plain(`${end.name} ${end.pct} ${end.money}`))).toEqual(['Se cair −4,5% R$ 82,5 mil', 'No meio +2,0% R$ 88,1 mil', 'Se subir +7,0% R$ 92,4 mil'])
    expect(plain(chartLabel(months, ranges, false))).toBe('Valor da carteira de jan até hoje, R$ 86.370, e faixa provável em 3 meses, até 05/04: de R$ 82,5 mil a R$ 92,4 mil.')
    expect(chartLabel(months, ranges, true)).toBe('Valor da carteira de jan até hoje, e faixa provável em 3 meses, até 05/04: de −4,5% a +7,0%.')
  })
  it('pior caso que ainda é ganho não se chama "Se cair", e o texto avisa que pode cair', () => {
    const fixed = wealth.projections.map(one => ({ ...one, whole: { lower: 86630, middle: 87900, upper: 89100, lower_pct: 0.3, middle_pct: 1.8, upper_pct: 3.2 } }))
    const steady = wealthRanges(fixed)
    expect(endLabels(steady).map(end => `${end.name}, ${end.pct}`)).toEqual(['No pior caso provável, +0,3%', 'No meio, +1,8%', 'No melhor caso provável, +3,2%'])
    const note = projectionNote({ ...wealth, projections: fixed }, false)
    for (const part of ['é uma estimativa, não promessa', 'o valor pode sair da área e cair', 'Cobre 86% da carteira', 'Não conta depósitos novos']) expect(note).toContain(part)
    expect(note).not.toContain('Se cair')
    // O texto maior tem de caber ao lado do gráfico.
    const chart = draw({ ranges: steady })
    expect(830 - chart.endLabels!.x).toBeGreaterThan(29 * 7)
  })
  it('os nomes seguem o número escrito, e valem para todos os prazos', () => {
    const [one, three] = ranges as [typeof ranges[0], typeof ranges[0]]
    const name = (...list: typeof ranges) => endLabels(list)[0]!.name
    expect(name({ ...three, lower_pct: -0.04 })).toBe('No pior caso provável')
    expect(name({ ...three, lower_pct: -0.1 })).toBe('Se cair')
    expect(name({ ...three, lower_pct: -9, upper_pct: -1 })).toBe('No pior caso provável')
    expect(name(one, { ...three, lower_pct: 0.3 })).toBe('No pior caso provável')
    expect(pointRows({ month: null, range: one }, true, [one, { ...three, lower_pct: 0.3 }])[0]!.name).toBe('No melhor caso provável')
  })
  it('meio em zero, de quem só tem bolsa: "igual a hoje", nunca +0,0%', () => {
    const only = wealthRanges(wealth.projections.map(one => ({ ...one, whole: { lower: 76351, middle: 86370, upper: 99757, lower_pct: -11.6, middle_pct: 0, upper_pct: 15.5 } })))
    expect(endLabels(only).map(end => plain(`${end.name}, ${end.pct}`))).toEqual(['Se cair, −11,6%', 'No meio, igual a hoje', 'Se subir, +15,5%'])
    expect(pointRows({ month: null, range: only[1]! }, true).map(row => row.text)).toEqual(['+15,5%', 'igual a hoje', '−11,6%'])
    expect(plain(pointRows({ month: null, range: only[1]! }, false)[1]!.text)).toBe('R$ 86,4 mil (igual a hoje)')
  })
  it('a ressalva vem sempre inteira', () => {
    expect(plain(projectionNote(wealth, false))).toBe('A área amarela é uma estimativa, não promessa: nos testes com o passado, os preços ficaram dentro da faixa em cerca de 3 de cada 4 vezes. Em 1 mês, até 01/02, de R$ 84,2 mil a R$ 89,3 mil. Cobre 86% da carteira; os fundos não têm projeção e entram com o valor de hoje. Não conta depósitos novos.')
    expect(projectionNote(wealth, true)).toContain('de −2,5% a +3,4%')
  })
  it('o que ficou parado: um papel, vários, ou nada', () => {
    const cdb = { key: 'CDB-1', name: 'CDB Vale Verde', asset_class: 'fixed_income' as const, value: 900, reason: 'no_rate' as const }
    const note = (left_out: Projection['left_out'], over = {}) => projectionNote({ ...wealth, projections: wealth.projections.map(one => ({ ...one, left_out, ...over })) }, false)
    expect(note([cdb])).toContain('Cobre 86% da carteira; CDB Vale Verde não tem projeção e entra com o valor de hoje.')
    expect(note([wealth.projections[0]!.left_out[0]!, cdb])).toContain('Litoral Crédito Privado e CDB Vale Verde não têm projeção e entram')
    expect(note([], { covered_pct: 100, uses_historical_ranges: true })).toContain('Cobre toda a carteira. Calculada da oscilação passada.')
    expect(note([cdb], { covered_pct: 99.8 })).toContain('Cobre 99% da carteira')
  })
  it('sem faixa, diz o motivo; faixa de menos da metade não é a da carteira', () => {
    expect(projectionNote({ ...wealth, projections: [] }, false)).toContain('nenhum papel da carteira tem histórico suficiente')
    const partial = wealth.projections.map(one => ({ ...one, represents_portfolio: false, whole: null, covered_pct: 31.4 }))
    expect(wealthRanges(partial)).toEqual([])
    expect(projectionNote({ ...wealth, projections: partial }, false)).toContain('só 31% da carteira tem histórico suficiente')
  })
  it('cada ponto se lê igual no balão e na tabela', () => {
    const last = { month: months.at(-1) as WealthMonth, range: null }
    expect([pointTitle(last, now), pointTitle({ month: months[0]!, range: null }, now), pointTitle({ month: null, range: ranges[1]! }, now)]).toEqual(['Hoje', '31/01', 'Em 3 meses, 05/04'])
    expect(pointRows(last, false).map(row => plain(row.text))).toEqual(['R$ 86.370,14', 'R$ 76.500,00'])
    expect(pointRows(last, true)).toEqual([{ key: 'earned', name: 'Rendeu no mês', text: '+2,1%' }])
  })
})
