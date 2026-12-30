/** Sem resposta há 5 s: avisamos que o servidor está ligando. */
export const WAKING_AFTER_MS = 5_000
/** Tempo total antes de desistir de uma chamada (Design.md, seção 9). */
export const GIVE_UP_AFTER_MS = 75_000
/** Intervalo entre consultas a /health. */
export const HEALTH_EVERY_MS = 3_000
/** O plano gratuito desliga após 15 min parado; antes disso, demora é só lentidão. */
const ASLEEP_AFTER_MS = 14 * 60_000

export interface ServerMonitor {
  /** Marca o início de uma chamada; a função devolvida marca o fim. */
  begin: () => (answered: boolean) => void
}

/**
 * Sabe se a API está dormindo a partir das próprias chamadas, sem requisição extra.
 * `onChange` recebe o início da chamada mais antiga à espera de um servidor que pode estar
 * desligado, ou `null`.
 */
export function createServerMonitor(onChange: (waitingSince: number | null) => void, now: () => number = Date.now): ServerMonitor {
  const pending = new Set<{ start: number }>()
  let answeredAt = Number.NEGATIVE_INFINITY

  function update() {
    const starts = [...pending].map(call => call.start).filter(start => start - answeredAt > ASLEEP_AFTER_MS)
    onChange(starts.length ? Math.min(...starts) : null)
  }

  return {
    begin() {
      const call = { start: now() }
      pending.add(call)
      update()
      return (answered) => {
        pending.delete(call)
        if (answered) answeredAt = now()
        update()
      }
    },
  }
}
