import type { AssetForecast, ForecastPoint, Market, Scorecard } from '~/types/api'
import { formatMoney, type Currency } from './br-format'

/** Faixa de preço de um prazo, igual para os dois mercados (Design.md, seção 7). */
export interface PriceRange {
  /** Prazo em sessões: pregões na B3, dias em cripto. */
  sessions: number
  lower: number
  median: number
  upper: number
  /** Nenhum modelo aprovado: a faixa vem só da oscilação passada. */
  isHistorical: boolean
  /** Fechamento de onde a faixa saiu. */
  referenceDate: string
  /** Dia em que o prazo termina. */
  targetDate: string
  /** Pontos por ano. Cripto não informa. */
  volatility: number | null
  modelVersion: string
}

export const DEFAULT_SESSIONS: Record<Market, number> = { b3: 21, crypto: 7 }

/** O modelo de cripto publica de 1 a 7 dias; três bastam para escolher. */
const CRYPTO_SESSIONS = [1, 3, 7]

export function rangesFromAssetForecast(rows: readonly AssetForecast[]): PriceRange[] {
  return rows
    .map(row => ({
      sessions: row.horizon_sessions,
      lower: row.lower,
      median: row.median,
      upper: row.upper,
      isHistorical: row.is_fallback,
      referenceDate: row.reference_date,
      targetDate: row.target_date,
      volatility: row.volatility,
      modelVersion: row.model_version,
    }))
    .sort((a, b) => a.sessions - b.sessions)
}

export function rangesFromCryptoForecasts(points: readonly ForecastPoint[]): PriceRange[] {
  return points
    .filter(point => CRYPTO_SESSIONS.includes(point.horizon_days))
    .map(point => ({
      sessions: point.horizon_days,
      lower: point.pred_lower,
      median: point.predicted_close,
      upper: point.pred_upper,
      isHistorical: point.is_fallback,
      referenceDate: new Date(Date.parse(point.target_time) - point.horizon_days * 86_400_000).toISOString().slice(0, 10),
      targetDate: point.target_time.slice(0, 10),
      volatility: null,
      modelVersion: point.model_version,
    }))
    .sort((a, b) => a.sessions - b.sessions)
}

/** O prazo escolhido; sem escolha, o padrão do mercado ou o primeiro que existir. */
export function pickRange(ranges: readonly PriceRange[] | null, sessions: number | null, market: Market): PriceRange | null {
  if (!ranges?.length) return null
  return ranges.find(range => range.sessions === sessions)
    ?? ranges.find(range => range.sessions === DEFAULT_SESSIONS[market])
    ?? ranges[0]!
}

/** `1 mês` na B3, `7 dias` em cripto. */
export function termLabel(sessions: number, market: Market): string {
  if (market === 'crypto') return sessions === 1 ? '1 dia' : `${sessions} dias`
  return ({ 5: '1 semana', 21: '1 mês', 63: '3 meses' } as Record<number, string>)[sessions] ?? `${sessions} pregões`
}

/** `até 29/01`, embaixo da faixa, no eixo do gráfico. O prazo é curto: o ano não faz falta. */
export function rangeEnd(range: PriceRange): string {
  const [, month, day] = range.targetDate.split('-')
  return `até ${day}/${month}`
}

export function rangeTitle(range: PriceRange | null): string {
  return range?.isHistorical ? 'Faixa histórica' : 'Faixa provável'
}

export function rangeSentence(range: PriceRange, market: Market, currency: Currency): string {
  const term = termLabel(range.sessions, market)
  const ends = `${formatMoney(range.lower, { currency })} e ${formatMoney(range.upper, { currency })}`
  return range.isHistorical
    ? `Pelo histórico, daqui a ${term} o preço costuma terminar entre ${ends}`
    : `Daqui a ${term}, o preço deve estar entre ${ends}`
}

/** De onde a faixa vem e o que ela não promete. */
export function rangeNote(range: PriceRange, market: Market): string {
  if (market === 'crypto') {
    const width = 'A largura da faixa vem do conjunto de criptomoedas que acompanhamos, não só desta.'
    return range.isHistorical ? `Vem só da oscilação passada. ${width}` : `É um cenário, não uma promessa. ${width}`
  }
  return range.isHistorical
    ? 'Vem só da oscilação passada. Nosso modelo ainda não é bom o bastante para prever este ativo.'
    : 'É um cenário, não uma promessa.'
}

/** Acerto do mesmo prazo, com link para o placar. `null` sem placar para mostrar. */
export function hitRateText(scorecard: Scorecard | null, sessions: number): { text: string, conclusive: boolean } | null {
  if (!scorecard) return null
  const row = scorecard.horizons.find(horizon => horizon.horizon_sessions === sessions)
  if (!row?.total || !row.is_conclusive) {
    return { text: 'Ainda há poucas faixas encerradas para dizer quanto acertamos.', conclusive: false }
  }
  return { text: `Nesse prazo, acertamos ${Math.round((row.hits / row.total) * 100)} de 100 vezes`, conclusive: true }
}

/**
 * Em quantas vezes o preço termina na faixa. O alvo é 8 de cada 10, e em ações a medida em prazo curto
 * confirma (79% em 1 semana, 78% em 1 mês). Em 3 meses foi menos: 75% de 2019 a 2025, 73% no último
 * ano (docs/ml/experiments.md, B3-2). Ao medir de novo, mude aqui e em `wealth-chart.ts`.
 */
export function hitChance(sessions: number, market: Market): { inside: number, total: number, isMeasured: boolean } {
  const isLong = market === 'b3' && sessions >= 63
  return isLong ? { inside: 3, total: 4, isMeasured: true } : { inside: 8, total: 10, isMeasured: false }
}

/** A ajuda ao lado de "Faixa provável". */
export function rangeHelp(range: Pick<PriceRange, 'sessions' | 'isHistorical'>, market: Market): string {
  const { inside, total, isMeasured } = hitChance(range.sessions, market)
  const meaning = isMeasured
    ? `Onde o preço deve estar no fim do prazo. Nos testes com o passado, terminou dentro dela em cerca de ${inside} de cada ${total} vezes.`
    : range.isHistorical
      ? `Onde o preço terminou, em ${inside} de cada ${total} casos, em prazos iguais no passado.`
      : `Onde o preço deve estar no fim do prazo, em ${inside} de cada ${total} casos, segundo nosso modelo.`
  return market === 'b3' ? `${meaning} Conta também os proventos do período.` : meaning
}
