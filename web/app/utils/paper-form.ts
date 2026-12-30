import type { Indexer, Paper, PaperTerms } from '~/types/portfolio'
import { parseBrNumber, toInputNumber } from './br-number'
import { paperRate } from './fixed-income'

/** O que a pessoa escolhe em "Como rende". */
export const INDEXER_CHOICES: readonly Indexer[] = ['cdi', 'prefixed', 'ipca', 'cdi_plus', 'selic']

export interface RateFields { indexer: Indexer, rate: string }

const MIN_CDI = 20

/** O que há de errado com a taxa digitada. Vazia não é erro: "não sei" é resposta. */
export function rateProblem({ indexer, rate }: RateFields): string | null {
  if (!rate.trim()) return null
  const value = parseBrNumber(rate)
  if (value === null) return indexer === 'cdi' ? 'Escreva só o número, como 110.' : 'Escreva só o número, como 6,2.'
  if (indexer === 'cdi') {
    // 1,1 no lugar de 110 seria lido como 1,1% do CDI.
    if (value < MIN_CDI) return 'Em % do CDI, 110 quer dizer 110% do CDI.'
    if (value > 300) return 'Confira a taxa: passa de 300% do CDI.'
  } else if (value > 100) {
    return 'Aqui a taxa é por ano. Para 110% do CDI, troque em “Como rende”.'
  }
  return null
}

/** Quatro casas são o que a API guarda. */
export function rateTerms({ indexer, rate }: RateFields): Pick<PaperTerms, 'indexer' | 'rate'> {
  const value = parseBrNumber(rate)
  return value === null ? { indexer: null, rate: null } : { indexer, rate: Math.round(value * 1e4) / 1e4 }
}

export interface PaperRateState extends RateFields {
  maturity: string
  /** "Não sei a taxa". */
  unknown: boolean
}

/** Começa pela taxa em uso, também a calculada: é ela que a pessoa confere. */
export function rateStateOf(paper: Paper): PaperRateState {
  const known = paperRate(paper)
  return {
    indexer: known?.indexer ?? paper.indexer ?? 'cdi',
    rate: known ? toInputNumber(known.rate) : '',
    maturity: paper.maturity_date ?? '',
    unknown: false,
  }
}

/**
 * O que gravar deste papel, ou `null` se nada mudou. A API troca todos os termos, então os que a
 * tela não mostra vão junto como estavam. Taxa calculada que ninguém tocou continua calculada.
 */
export function changedTerms(paper: Paper, state: PaperRateState): PaperTerms | null {
  const before = rateStateOf(paper)
  const informed = paper.rate != null
  const rateChanged = state.unknown ? informed : state.rate !== before.rate || (state.indexer !== before.indexer && !!state.rate.trim())
  const maturityChanged = state.maturity !== before.maturity
  if (!rateChanged && !maturityChanged) return null
  const kept = { indexer: paper.indexer ?? null, rate: paper.rate ?? null }
  return {
    issuer: paper.issuer ?? null,
    issued_on: paper.issued_on ?? null,
    liquidity: paper.liquidity ?? null,
    ...(rateChanged ? rateTerms(state.unknown ? { ...state, rate: '' } : state) : kept),
    maturity_date: state.maturity || null,
  }
}
