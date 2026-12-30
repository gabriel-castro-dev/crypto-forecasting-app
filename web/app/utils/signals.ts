import type { Signal } from '~/types/api'
import { formatDay, formatMoney, formatShare } from './br-format'
import { priceNumber } from './price-chart'
import { termLabel } from './price-range'

export interface SignalView {
  /** O número do sinal, no quadradinho. */
  tile: string
  title: string
  text: string
}

/** A API manda a oscilação por ano; na tela ela aparece por pregão. */
const perSession = (yearly: number) => formatShare(yearly / Math.sqrt(252))

/** Um sinal da B3 em linguagem comum: o fato, o motivo e a data. Nunca diz o que fazer. */
export function signalView(signal: Signal, now = new Date()): SignalView | null {
  const values = signal.reason_values
  const term = termLabel(signal.horizon_sessions, 'b3')
  const measured = `Medido em ${formatDay(signal.date, now)}.`

  switch (signal.kind) {
    case 'above_range':
    case 'below_range': {
      const above = signal.kind === 'above_range'
      const limit = above ? values.upper : values.lower
      if (limit === undefined || values.price === undefined) return null
      const range = signal.is_fallback ? 'faixa histórica' : 'faixa provável'
      const claim = `${signal.is_fallback ? 'O histórico apontava' : 'Previmos'} ${above ? 'até' : 'no mínimo'} ${formatMoney(limit)} em ${term}`
      return {
        tile: priceNumber(values.price),
        title: above ? `O preço passou da ${range}` : `O preço ficou abaixo da ${range}`,
        text: `${claim}; terminou em ${formatMoney(values.price)} em ${formatDay(signal.date, now)}, já somando os proventos.`,
      }
    }
    case 'risk_up':
    case 'risk_down': {
      if (values.volatility === undefined || values.usual_volatility === undefined) return null
      return {
        tile: perSession(values.volatility),
        title: signal.kind === 'risk_up' ? 'O preço está oscilando mais' : 'O preço está oscilando menos',
        text: `Oscila cerca de ${perSession(values.volatility)} por dia. O normal dele é ${perSession(values.usual_volatility)}. ${measured}`,
      }
    }
    case 'stronger_than_ibovespa':
    case 'weaker_than_ibovespa': {
      if (values.relative_percentile === undefined) return null
      const stronger = signal.kind === 'stronger_than_ibovespa'
      const share = stronger ? values.relative_percentile : 100 - values.relative_percentile
      return {
        tile: `${Math.round(share)}%`,
        title: `Mais ${stronger ? 'forte' : 'fraco'} que o Ibovespa`,
        text: `Para ${term}, o modelo o vê ${stronger ? 'acima' : 'abaixo'} de ${Math.round(share)}% dos ativos que acompanhamos. ${measured}`,
      }
    }
    default:
      return null
  }
}
