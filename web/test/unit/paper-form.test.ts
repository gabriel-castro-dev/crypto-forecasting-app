import { describe, expect, it } from 'vitest'
import type { Paper } from '../../app/types/portfolio'
import { emptyMovement, emptyPaper, fundSchema, movementSchema, paperSchema } from '../../app/utils/off-exchange-form'
import { changedTerms, rateProblem, rateStateOf, rateTerms } from '../../app/utils/paper-form'

const paper = (over: Partial<Paper> = {}): Paper => ({
  id: 'p1', code: 'CDB1', name: 'CDB Banco Um', kind: 'cdb', issuer: 'Banco Um', is_matured: false, quantity: 1, value: 1100, value_date: '2026-12-29', basis: 'estimated',
  issued_on: '2025-01-02', liquidity: 'daily', maturity_date: '2027-06-14', ...over,
})

describe('taxa', () => {
  it('1,1 no lugar de 110 é recusado com a explicação', () => {
    expect(rateProblem({ indexer: 'cdi', rate: '1,1' })).toBe('Em % do CDI, 110 quer dizer 110% do CDI.')
    expect(rateProblem({ indexer: 'cdi', rate: '110' })).toBeNull()
    expect(rateProblem({ indexer: 'cdi', rate: '1000' })).toContain('300%')
    expect(rateProblem({ indexer: 'ipca', rate: '110' })).toContain('por ano')
    expect(rateProblem({ indexer: 'ipca', rate: 'seis' })).toContain('só o número')
    expect(rateProblem({ indexer: 'cdi', rate: ' ' })).toBeNull()
  })
  it('vazia apaga o índice junto, porque a API não aceita um sem o outro', () => {
    expect(rateTerms({ indexer: 'cdi', rate: '' })).toEqual({ indexer: null, rate: null })
    expect(rateTerms({ indexer: 'ipca', rate: '6,25' })).toEqual({ indexer: 'ipca', rate: 6.25 })
  })
  it('calculada que ninguém tocou não vira informada', () => {
    const calculated = paper({ inferred_rate: 110, rate_source: 'report' })
    const state = rateStateOf(calculated)
    expect(state).toMatchObject({ indexer: 'cdi', rate: '110' })
    expect(changedTerms(calculated, state)).toBeNull()
    expect(changedTerms(calculated, { ...state, maturity: '2028-01-01' })).toMatchObject({ indexer: null, rate: null, maturity_date: '2028-01-01' })
  })
  it('corrigir a taxa mantém os outros termos do papel', () => {
    const calculated = paper({ inferred_rate: 110 })
    expect(changedTerms(calculated, { ...rateStateOf(calculated), rate: '108' })).toEqual({
      issuer: 'Banco Um', issued_on: '2025-01-02', liquidity: 'daily', maturity_date: '2027-06-14', indexer: 'cdi', rate: 108,
    })
  })
  it('"não sei" só grava quando havia taxa informada; trocar só o índice sem número não grava', () => {
    const informed = paper({ indexer: 'cdi', rate: 100 })
    expect(changedTerms(informed, { ...rateStateOf(informed), unknown: true })).toMatchObject({ indexer: null, rate: null })
    expect(changedTerms(paper(), { ...rateStateOf(paper()), unknown: true })).toBeNull()
    expect(changedTerms(paper(), { ...rateStateOf(paper()), indexer: 'ipca' })).toBeNull()
  })
})

describe('lançar fora da bolsa', () => {
  const today = '2026-12-30'
  const errors = (result: { success: boolean, error?: { issues: { path: PropertyKey[] }[] } }) => result.error?.issues.map(issue => issue.path[0]) ?? []
  it('papel: o mínimo é emissor, valor e data; Tesouro pede o nome do título', () => {
    const state = { ...emptyPaper(new Date('2026-12-30T12:00:00Z')), issuer: 'Banco Um', amount: '1.000,00' }
    expect(paperSchema(today).safeParse(state).success).toBe(true)
    expect(errors(paperSchema(today).safeParse({ ...state, issuer: ' ' }))).toEqual(['issuer'])
    expect(errors(paperSchema(today).safeParse({ ...state, kind: 'treasury' }))).toEqual(['bond'])
    expect(errors(paperSchema(today).safeParse({ ...state, rate: '1,1', maturity: '2020-01-01' }))).toEqual(['maturity', 'rate'])
    expect(errors(paperSchema(today).safeParse({ ...state, date: '2027-01-01' }))).toEqual(['date'])
  })
  it('resgate de uma parte pede a quantidade; de tudo, não', () => {
    const state = { ...emptyMovement('redemption', new Date('2026-12-30T12:00:00Z')), amount: '10' }
    expect(movementSchema(state, today).safeParse(state).success).toBe(true)
    expect(errors(movementSchema({ ...state, part: 'some' }, today).safeParse(state))).toEqual(['quantity'])
  })
  it('fundo precisa ser escolhido', () => {
    expect(errors(fundSchema(today).safeParse({ fund: null, amount: '10', date: today }))).toEqual(['fund'])
  })
})
