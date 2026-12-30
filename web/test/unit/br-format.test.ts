import { describe, expect, it } from 'vitest'
import { closedOn, closingLabel, copyLabel, dayOf, formatDay, formatMoney, formatNearDay, formatShare, hiddenMoney, relativeDay, spokenChange, staleLabel, updatedLabel } from '../../app/utils/br-format'

// 30/12/2026, 09:30 em Brasília
const now = new Date('2026-12-30T12:30:00Z')
const plain = (text: string) => text.replaceAll('\u00a0', ' ')

it('perto da virada, dia e mês bastam', () => {
  const now = new Date('2026-12-30T12:00:00Z')
  expect(formatNearDay('2027-01-04', now)).toBe('04/01')
  expect(formatNearDay('2027-12-29', now)).toBe('29/12/2027')
})

describe('dinheiro e porcentagem', () => {
  it('reais e dólares, com sinal de menos verdadeiro', () => {
    expect(plain(formatMoney(38886.9))).toBe('R$ 38.886,90')
    expect(plain(formatMoney(-101.88))).toBe('−R$ 101,88')
    expect(plain(formatMoney(170.79, { sign: true }))).toBe('+R$ 170,79')
    expect(plain(formatMoney(98123.4, { currency: 'USD' }))).toBe('US$ 98.123,40')
  })
  it('abaixo de 1 mostra mais casas; zero não', () => {
    expect(plain(formatMoney(0.1464))).toBe('R$ 0,1464')
    expect(plain(formatMoney(0.00001234, { currency: 'USD' }))).toBe('US$ 0,00001234')
    expect(plain(formatMoney(0))).toBe('R$ 0,00')
  })
  it('sem dado nunca vira zero', () => {
    expect(formatMoney(null)).toBe('Sem dado')
    expect(formatShare(undefined)).toBe('Sem dado')
  })
  it('oculto mantém a moeda', () => {
    expect(plain(hiddenMoney('USD'))).toBe('US$ ••••')
  })
  it('leitor de tela ouve alta e queda', () => {
    expect(spokenChange(1.12, '+1,12%')).toBe('alta de 1,12%')
    expect(spokenChange(-2.14, '−2,14%')).toBe('queda de 2,14%')
    expect(spokenChange(0, '0,00%')).toBe('sem variação, 0,00%')
  })
})

describe('datas em Brasília', () => {
  it('data de pregão não muda de dia; instante usa o fuso', () => {
    expect(dayOf('2026-12-29')).toBe('2026-12-29')
    expect(dayOf('2026-12-30T01:00:00Z')).toBe('2026-12-29')
    expect(formatDay('lixo', now)).toBe('Sem dado')
  })
  it('ano só quando não é o corrente', () => {
    expect(formatDay('2026-12-29', now)).toBe('29/12')
    expect(formatDay('2025-12-29', now)).toBe('29/12/2025')
  })
  it('hoje, ontem e dia da semana', () => {
    expect(relativeDay('2026-12-30', now)).toBe('hoje')
    expect(relativeDay('2026-12-25', now)).toBe('sexta')
    expect(relativeDay('2026-12-23', now)).toBe('')
  })
  it('frases do Design.md, seção 10', () => {
    expect(closedOn('2026-12-29', now)).toBe('Fechamento de ontem, 29/12.')
    expect(closingLabel('2026-12-29', now)).toBe('Preços do fechamento de ontem, 29/12')
    expect(closingLabel('2027-01-08', new Date('2027-01-11T12:00:00Z'))).toBe('Preços do fechamento de sexta, 08/01')
    expect(staleLabel('2026-12-23', 2, now)).toBe('Preços parados em 23/12, 2 pregões atrás. O valor pode ter mudado.')
    expect(staleLabel('2026-12-23', null, now)).toBe('Preços parados em 23/12. O valor pode ter mudado.')
    expect(updatedLabel('2026-12-30T12:00:00Z', now)).toBe('Atualizado hoje, 09:00')
    expect(copyLabel('2026-12-28', '2026-12-29T12:12:00Z', now)).toBe('Valores de 28/12, vistos ontem às 09:12.')
  })
})
