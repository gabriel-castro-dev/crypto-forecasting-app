import { describe, expect, it } from 'vitest'
import type { Scorecard } from '~/types/api'
import { hitsPer100, scoreBasis, scoreHeadline } from '~/utils/scorecard'

const now = new Date('2026-12-30T15:00:00Z')
const score = (patch: Partial<Scorecard>): Scorecard => ({
  market: 'b3', expected_rate: 0.8, hits: 0, total: 0, historical: 0, sessions: 0, is_conclusive: false, horizons: [], latest: [], ...patch,
})

describe('placar', () => {
  it('sem faixa encerrada, explica quando sai o primeiro resultado', () => {
    expect(scoreHeadline(score({})).title).toBe('Ainda não há resultado para mostrar')
    expect(scoreHeadline(score({})).text).toContain('5 pregões depois')
  })

  it('muitas faixas de poucos pregões ainda não viram porcentagem', () => {
    const few = score({ hits: 260, total: 300, historical: 300, sessions: 2 })
    expect(hitsPer100(few)).toBeNull()
    expect(scoreHeadline(few).title).toBe('300 faixas encerradas, ainda é pouco para uma conclusão')
    expect(scoreHeadline(few).text).toContain('Elas terminaram em 2 pregões diferentes')
  })

  it('conclusivo compara com o esperado e diz quando a faixa era histórica', () => {
    const done = score({ hits: 3393, total: 4350, sessions: 60, is_conclusive: true, from: '2026-07-01', to: '2026-12-29' })
    expect(scoreHeadline(done)).toEqual({ title: 'A faixa provável acertou 78 de cada 100 vezes', text: 'O esperado é 80. Cada ponto é uma faixa em 100: cheio quando o preço terminou dentro dela.' })
    expect(scoreBasis(done, now)).toBe('4.350 faixas encerradas, de 01/07 a 29/12.')
    expect(scoreHeadline({ ...done, historical: 4350 }).title).toBe('A faixa histórica acertou 78 de cada 100 vezes')
    expect(scoreBasis({ ...done, historical: 4350 }, now)).toContain('Todas são históricas: vêm da oscilação passada')
  })
})
