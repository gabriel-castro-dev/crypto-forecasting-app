import type { Risk } from '~/types/portfolio'
import { formatDay } from './br-format'
import { formatNumber } from './format'
import { CLASS_LOOK } from './asset-class'
import type { Holding } from './holdings'

/** A maior posição e as três maiores, em tudo que a pessoa tem. As linhas já vêm da maior para a menor. */
export function concentration(rows: readonly Pick<Holding, 'title' | 'fullName' | 'assetClass' | 'weight'>[]): { title: string, reference: string } {
  const held = rows.filter(row => row.weight !== null)
  const [top] = held
  if (!top) return { title: '', reference: '' }
  if (held.length === 1) return { title: `Tudo que você tem está em ${top.fullName}.`, reference: '' }
  const three = held.length > 3 ? ` As 3 maiores somam ${formatNumber(held.slice(0, 3).reduce((sum, row) => sum + row.weight!, 0), 1)}%.` : ''
  return {
    title: `Sua maior posição é ${top.fullName}, com ${formatNumber(top.weight!, 1)}% da carteira.${three}`,
    reference: `Se os ${held.length} papéis tivessem partes iguais, cada um teria ${formatNumber(100 / held.length, 1)}%.`,
  }
}

/** Valor "perto de": dois algarismos significativos, para não parecer exato. */
export function approximate(value: number): number {
  if (!value) return 0
  const unit = 10 ** Math.max(0, Math.floor(Math.log10(Math.abs(value))) - 1)
  return Math.round(value / unit) * unit
}

/** "De 14 a 26/10. Ainda faltam 1,8% para voltar ao topo." */
export function drawdownText(drawdown: NonNullable<Risk['drawdown']>, now = new Date()): string {
  const [start, end] = [formatDay(drawdown.start_date, now), formatDay(drawdown.end_date, now)]
  const sameMonth = drawdown.start_date.slice(0, 7) === drawdown.end_date.slice(0, 7)
  const missing = formatNumber(drawdown.to_recover_pct, 1)
  const recovery = missing === '0,0'
    ? 'Já voltou ao topo.'
    : `Ainda ${missing.startsWith('1,') || missing.startsWith('0,') ? 'falta' : 'faltam'} ${missing}% para voltar ao topo.`
  return `De ${sameMonth ? start.slice(0, 2) : start} a ${end}. ${recovery}`
}

const MAX_SECTORS = 8

/** Peso por setor; quem não tem setor aparece pelo tipo. Do nono em diante, "Outros". */
export function sectorRows(risk: Risk): { label: string, weight: number }[] {
  const rows = risk.sector_weights.map(row => ({
    label: row.sector ?? (row.asset_class === 'stock' ? 'Ações sem setor' : row.asset_class ? CLASS_LOOK[row.asset_class].plural : 'Sem setor'),
    weight: row.weight_pct,
  })).sort((a, b) => b.weight - a.weight)
  if (rows.length <= MAX_SECTORS) return rows
  const rest = rows.slice(MAX_SECTORS - 1).reduce((sum, row) => sum + row.weight, 0)
  return [...rows.slice(0, MAX_SECTORS - 1), { label: 'Outros', weight: rest }]
}
