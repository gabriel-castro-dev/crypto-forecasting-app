import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { publishedRuleChanges, readRuleChanges } from '../../config/rule-changes'
import type { RuleChange } from '../../app/utils/rule-changes'
import { boldParts, effectiveLabel, mayAffectLabel, noticeVersion, ruleChangeForHome, ruleChangeImpact, ruleChangeSections, sortRuleChanges } from '../../app/utils/rule-changes'

const change: RuleChange = {
  id: 'regra', title: 'Regra', topic: 'bolsa', effective_date: '2027-01-01', published_on: '2026-12-30', checked_on: '2026-12-30',
  what_changes: 'Muda.', who: 'Quem investe.', when: 'Em 2027.', what_to_do: 'Nada.',
  affects: { asset_classes: ['fii'], crypto_mode: false, note: 'Não sabemos quais.' },
  sources: [{ label: 'Lei', url: 'https://www.planalto.gov.br/lei' }],
}

describe('arquivos dos avisos', () => {
  let dir: string
  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'mudancas-'))
  })
  afterEach(() => rmSync(dir, { recursive: true }))
  const save = (content: object, name = 'regra') => writeFileSync(join(dir, `${name}.json`), JSON.stringify(content))
  const source = (url: string) => ({ sources: [{ label: 'Lei', url }] })

  it('os avisos do repositório são válidos', () => {
    expect(readRuleChanges(fileURLToPath(new URL('../../app/content/mudancas', import.meta.url))).length).toBeGreaterThan(0)
  })

  it('só o aprovado sai, sem os campos de revisão', () => {
    save({ ...change, approved: true, review_note: 'Conferir.' })
    save({ ...change, id: 'rascunho', approved: false }, 'rascunho')
    expect(publishedRuleChanges(readRuleChanges(dir))).toEqual([change])
  })

  it.each([
    ['sem aprovação explícita', { approved: undefined }],
    ['aprovação que não é true nem false', { approved: 'true' }],
    ['campo vazio', { who: ' ' }],
    ['data que não existe', { effective_date: '2027-02-30' }],
    ['data em outro formato', { checked_on: '30/12/2026' }],
    ['tipo de ativo desconhecido', { affects: { asset_classes: ['acoes'], crypto_mode: false } }],
    ['tipo de título desconhecido', { affects: { asset_classes: [], crypto_mode: false, papers: { kinds: ['LCI'] } } }],
    ['campo desconhecido', { revisar: 'nota' }],
    ['id diferente do nome do arquivo', { id: 'outra' }],
    ['sem fonte', { sources: [] }],
    ['fonte sem https', source('http://www.planalto.gov.br/lei')],
    ['fonte de site privado', source('https://www.normaslegais.com.br/lei')],
    ['fonte que imita domínio oficial', source('https://www.gov.br.exemplo.com/lei')],
    ['fonte com domínio colado', source('https://falsogov.br/lei')],
    ['fonte com usuário no endereço', source('https://gov.br@exemplo.com/lei')],
    ['recomendação de compra', { what_to_do: 'Compre antes da virada do ano.' }],
    ['recomendação de venda', { what_to_do: 'Venda agora.' }],
  ])('recusa %s', (_, wrong) => {
    save({ ...change, approved: false, ...wrong })
    expect(() => readRuleChanges(dir)).toThrow(/Aviso inválido em regra\.json/)
  })

  it('aceita falar de compra e venda sem recomendar', () => {
    save({ ...change, approved: false, who: 'Quem vende ações. O preço de compra e o valor da venda contam.' })
    expect(readRuleChanges(dir)).toHaveLength(1)
  })
})

describe('avisos na tela', () => {
  const on = (id: string, effective_date: string) => ({ ...change, id, effective_date })

  it('vira de "vai valer" para "vale" na meia-noite de Brasília', () => {
    expect(effectiveLabel(change, new Date('2027-01-01T02:59:00Z'))).toBe('Vai valer em 01/01/2027')
    expect(effectiveLabel(change, new Date('2027-01-01T03:00:00Z'))).toBe('Vale desde 01/01/2027')
  })
  it('primeiro as próximas a valer, depois as mais recentes', () => {
    const list = [on('antiga', '2026-01-01'), on('distante', '2027-06-01'), on('recente', '2026-11-06'), on('proxima', '2027-01-01')]
    expect(sortRuleChanges(list, new Date('2026-12-30T12:00:00Z')).map(item => item.id)).toEqual(['proxima', 'distante', 'recente', 'antiga'])
  })
  it('a nota fecha "Para quem", menos quando vai para o bloco da carteira', () => {
    expect(ruleChangeSections(change)[1]).toEqual({ title: 'Para quem', text: 'Quem investe. Não sabemos quais.' })
    expect(ruleChangeSections(change, { withNote: false })[1]?.text).toBe('Quem investe.')
  })
  it('separa o negrito', () => {
    expect(boldParts('O **fundo** paga.')).toEqual([{ text: 'O ', bold: false }, { text: 'fundo', bold: true }, { text: ' paga.', bold: false }])
  })
})

describe('pode afetar a carteira', () => {
  const positions = [{ symbol: 'KNCR11', asset_class: 'fii' }, { symbol: 'ITUB4', asset_class: 'stock' }, { symbol: 'HGLG11', asset_class: 'fii' }, { symbol: 'XXXX3', asset_class: null }] as const

  it('só com ativo de um tipo listado no aviso', () => {
    expect(ruleChangeImpact(change, { positions })).toEqual({ mayAffect: true, symbols: ['KNCR11', 'HGLG11'], papers: [], spared: [] })
    expect(ruleChangeImpact(change, { positions: [] })).toEqual({ mayAffect: false, symbols: [], papers: [], spared: [] })
  })
  it('aviso de cripto vale para quem usa cripto, mesmo sem posição', () => {
    const crypto = { ...change, affects: { asset_classes: [], crypto_mode: true } }
    expect(ruleChangeImpact(crypto, { positions, usesCrypto: true })).toEqual({ mayAffect: true, symbols: [], papers: [], spared: [] })
    expect(ruleChangeImpact(crypto, { positions }).mayAffect).toBe(false)
    expect(ruleChangeImpact(change, { positions: [], usesCrypto: true }).mayAffect).toBe(false)
  })
  it('renda fixa: só os tipos do aviso, sem os emitidos antes da regra e sem repetir nome', () => {
    const rule = { ...change, affects: { asset_classes: [], crypto_mode: false, papers: { kinds: ['lci' as const, 'lca' as const], issued_from: '2027-01-01' } } }
    const paper = (name: string, kind: 'lci' | 'lca' | 'cdb', issued_on: string | null) => ({ name, kind, issued_on })
    const papers = [paper('LCI Nova', 'lci', '2027-01-01'), paper('LCI Antiga', 'lci', '2026-12-31'), paper('LCA Sem Data', 'lca', null), paper('LCA Sem Data', 'lca', null), paper('CDB', 'cdb', '2027-02-01')]
    const [before, after] = [new Date('2026-12-30T15:00:00Z'), new Date('2027-02-10T15:00:00Z')]
    expect(ruleChangeImpact(rule, { positions, papers }, after)).toEqual({ mayAffect: true, symbols: [], papers: ['LCI Nova', 'LCA Sem Data'], spared: ['LCI Antiga'] })
    // Antes de a regra começar, o título sem data só pode ser antigo.
    expect(ruleChangeImpact(rule, { positions, papers: papers.slice(1) }, before)).toEqual({ mayAffect: false, symbols: [], papers: [], spared: ['LCI Antiga', 'LCA Sem Data', 'LCA Sem Data'] })
    expect(ruleChangeImpact(rule, { positions }, after)).toEqual({ mayAffect: false, symbols: [], papers: [], spared: [] })
    expect(ruleChangeImpact(change, { positions: [], papers }).mayAffect).toBe(false)
  })
  it('lista até três ativos; depois, conta', () => {
    expect(mayAffectLabel([])).toBe('')
    expect(mayAffectLabel(['A'])).toBe('Pode afetar A')
    expect(mayAffectLabel(['A', 'B'])).toBe('Pode afetar A e B')
    expect(mayAffectLabel(['A', 'B', 'C'])).toBe('Pode afetar A, B e C')
    expect(mayAffectLabel(['A', 'B', 'C', 'D'])).toBe('Pode afetar A, B e mais 2')
  })
})

describe('mudança no Início', () => {
  const positions = [{ symbol: 'KNCR11', asset_class: 'fii' }] as const
  const home = (changes: RuleChange[], opened: string[] = [], day = '2026-12-30') =>
    ruleChangeForHome(changes, { positions, opened, now: new Date(`${day}T12:00:00-03:00`) })?.change.id ?? null

  it('só a que pode afetar, ainda não aberta e publicada há até 30 dias', () => {
    expect(ruleChangeForHome([change], { positions, opened: [], now: new Date('2026-12-30T12:00:00-03:00') })?.symbols).toEqual(['KNCR11'])
    expect(home([{ ...change, affects: { asset_classes: ['bdr'], crypto_mode: true } }])).toBeNull()
    expect(home([change], [noticeVersion(change)])).toBeNull()
    expect(home([change], [], '2027-01-29')).toBe('regra')
    expect(home([change], [], '2027-01-30')).toBeNull()
  })
  it('regra antiga publicada agora fica só em Mudanças', () => {
    expect(home([{ ...change, effective_date: '2026-11-30' }])).toBe('regra')
    expect(home([{ ...change, effective_date: '2026-11-29' }])).toBeNull()
  })
  it('corrigida, volta a ser nova', () => {
    const corrected = { ...change, published_on: '2026-11-01', correction: { date: '2026-12-29', text: 'a data.' } }
    expect(home([corrected], ['regra@2026-11-01'])).toBe('regra')
    expect(home([corrected], [noticeVersion(corrected)])).toBeNull()
  })
  it('com duas, a que começa a valer primeiro', () => {
    expect(home([{ ...change, id: 'depois', effective_date: '2027-06-01' }, change])).toBe('regra')
  })
})
