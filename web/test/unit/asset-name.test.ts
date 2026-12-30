import { describe, expect, it } from 'vitest'
import { assetName, searchTerms } from '../../app/utils/asset-name'

describe('nome do ativo', () => {
  it('usa o nome comum das mais conhecidas, também quando a B3 só repete o código', () => {
    expect(assetName('BBAS3', 'BCO BRASIL S.A.')).toBe('Banco do Brasil')
    expect(assetName('AAPL34', 'AAPL34')).toBe('Apple')
    expect(assetName('ZZZZ34', 'ZZZZ34')).toBeNull()
  })
  it('tira a parte jurídica e as maiúsculas', () => {
    expect(assetName('VBBR3', 'VIBRA ENERGIA S.A.')).toBe('Vibra Energia')
    expect(assetName('MOVI3', 'MOVIDA PARTICIPACOES SA')).toBe('Movida Participações')
    expect(assetName('WEGE3', 'WEG S.A.')).toBe('WEG')
    expect(assetName('MRVE3', 'MRV ENGENHARIA E PARTICIPACOES S.A.')).toBe('MRV Engenharia e Participações')
  })
  it('mantém as siglas de ETF e FII e o nome que já veio bom', () => {
    expect(assetName('BOVA11', 'ISHARES BOVA')).toBe('iShares BOVA')
    expect(assetName('BTLG11', 'FII BTLG')).toBe('FII BTLG')
    expect(assetName('ITUB4', 'Itaú')).toBe('Itaú')
  })
})

it('procura também pelo nome comum', () => {
  expect(searchTerms('banco do brasil')).toEqual(['BBAS', 'banco do brasil'])
  expect(searchTerms('Itaú')).toEqual(['ITSA', 'ITUB', 'Itaú'])
  expect(searchTerms('google')).toEqual(['GOGL', 'google'])
  expect(searchTerms('PETR4')).toEqual(['PETR4'])
  expect(searchTerms('it')).toEqual(['it'])
})
