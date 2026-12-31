import type { RouteLocationRaw } from 'vue-router'
import type { WealthClass } from './asset-class'
import { rem } from './scale'
import type { TextPart } from './text-parts'

export interface GroupedRow {
  /** Única na tabela. */
  key: string
  title: string
  /** Segunda linha: "Itaú Unibanco, 200 × 38,42". */
  detail?: string | readonly TextPart[]
  /** Sem endereço, a linha é botão e emite `select`. */
  to?: RouteLocationRaw
}

export interface GroupedColumn<Row> {
  key: string
  label: string
  /** Largura em px do desenho: tela larga, até 1360 px, e ao lado do detalhe. */
  widths: readonly [wide: number, medium: number, compact: number]
  /** Some quando a lista tem menos de 930 px. */
  optional?: boolean
  /** Papel que não tem este dado: a célula fica vazia, também para o leitor de tela. */
  empty?: (row: Row) => boolean
}

export interface RowGroup<Row> {
  assetClass: WealthClass
  value: number | null
  result?: number | null
  weight?: number | null
  rows: readonly Row[]
}

/** Uma parte que não veio: bloco cinza no lugar da classe, com o motivo ao lado. */
export interface GroupProblem {
  key: string
  /** "Fundos" */
  label: string
  /** "Não carregou" */
  status: string
  text: string
  canRetry: boolean
}

/** Grades de cada largura, para as variáveis de CSS de `<GroupedTable>`. */
export function columnTemplates<Row>(columns: readonly GroupedColumn<Row>[]): Record<string, string> {
  const template = (list: readonly GroupedColumn<Row>[], size: 0 | 1 | 2) => ['minmax(0, 1fr)', ...list.map(column => rem(column.widths[size]))].join(' ')
  // Em monitor grande, a sobra é dividida entre as colunas: o número não fica longe do nome do papel.
  const spread = ['minmax(0, 3.4fr)', ...columns.map(({ widths: [width] }) => `minmax(${rem(width)}, ${width / 100}fr)`)].join(' ')
  return {
    '--cols-big': spread,
    '--cols-wide': template(columns, 0),
    '--cols-medium': template(columns, 1),
    '--cols-small': template(columns.filter(column => !column.optional), 1),
    '--cols-compact': template(columns, 2),
  }
}
