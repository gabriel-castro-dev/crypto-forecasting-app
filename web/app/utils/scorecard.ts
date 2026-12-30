import type { EndedForecast, Scorecard } from '~/types/api'
import { formatDay, formatMoney } from './br-format'
import { formatNumber } from './format'
import { termLabel } from './price-range'

/** Pregões distintos a partir dos quais a API considera o placar conclusivo. */
export const CONCLUSIVE_SESSIONS = 20

type Hits = Pick<Scorecard, 'hits' | 'total' | 'is_conclusive'>

/** Acertos em cada 100, ou `null` sem casos suficientes. */
export function hitsPer100(row: Hits): number | null {
  return row.total && row.is_conclusive ? Math.round((row.hits / row.total) * 100) : null
}

const count = (value: number, one: string, many: string) => `${formatNumber(value, 0)} ${value === 1 ? one : many}`

export interface ScoreHeadline { title: string, text: string }

/** A resposta da tela, conforme quanto já dá para concluir. */
export function scoreHeadline(score: Scorecard): ScoreHeadline {
  if (!score.total) {
    return {
      title: 'Ainda não há resultado para mostrar',
      text: 'Uma faixa só pode ser conferida quando o prazo dela termina. As primeiras são as de 1 semana: o resultado sai 5 pregões depois de a faixa ser publicada. As de 1 mês levam 21 pregões, e as de 3 meses, 63.',
    }
  }
  const per100 = hitsPer100(score)
  if (per100 === null) {
    return {
      title: `${count(score.total, 'faixa encerrada', 'faixas encerradas')}, ainda é pouco para uma conclusão`,
      text: `${score.total === 1 ? 'Ela terminou' : 'Elas terminaram'} em ${count(score.sessions, 'pregão', 'pregões diferentes')}. Os ativos costumam subir e cair juntos no mesmo dia, então a conta só diz algo a partir de ${CONCLUSIVE_SESSIONS} pregões.`,
    }
  }
  const name = score.historical === score.total ? 'A faixa histórica' : 'A faixa provável'
  return {
    title: `${name} acertou ${per100} de cada 100 vezes`,
    text: `O esperado é ${Math.round(score.expected_rate * 100)}. Cada ponto é uma faixa em 100: cheio quando o preço terminou dentro dela.`,
  }
}

/** `4.350 faixas encerradas, de 01/07 a 29/12. 1.200 eram históricas, sem modelo.` */
export function scoreBasis(score: Scorecard, now = new Date()): string {
  const period = score.from && score.to ? `, de ${formatDay(score.from, now)} a ${formatDay(score.to, now)}` : ''
  const base = `${count(score.total, 'faixa encerrada', 'faixas encerradas')}${period}.`
  if (!score.historical) return base
  const historical = score.historical === score.total
    ? (score.total === 1 ? 'É histórica' : 'Todas são históricas')
    : `${count(score.historical, 'é histórica', 'são históricas')}`
  return `${base} ${historical}: ${score.historical === 1 ? 'vem' : 'vêm'} da oscilação passada, sem modelo.`
}

export function endedText(row: EndedForecast): string {
  const verb = row.is_fallback ? 'O histórico apontava' : 'Previmos'
  return `${verb} de ${formatMoney(row.lower)} a ${formatMoney(row.upper)} em ${termLabel(row.horizon_sessions, 'b3')}. Terminou em ${formatMoney(row.final_price)}.`
}
