import { num } from './data.mjs'
const p = (v) => +v.toFixed(1)
const line = (s, X, Y) => s.map((v, i) => (i ? 'L' : 'M') + p(X(i)) + ' ' + p(Y(v))).join('')
function ticks(lo, hi, n) {
  const raw = (hi - lo) / n, m = 10 ** Math.floor(Math.log10(raw)), st = [1, 2, 5, 10].map(k => k * m).find(k => k >= raw)
  const out = []; for (let t = Math.ceil(lo / st) * st; t <= hi; t += st) out.push(+t.toFixed(4)); return out
}

/** Preço de 1 ano com a faixa provável saindo do último fechamento. */
export function preco({ s, faixa, w = 700, h = 300, meses, avancado = false, rot = 'ITUB4', prazo }) {
  const L = 4, R = faixa ? 0 : 46, B = 26, T = 14, axis = 44
  const ult = s.at(-1), n = s.length, fw = faixa ? Math.round(w * .24) : 0
  const lo = Math.min(Math.min(...s) * .985, faixa ? faixa[0] * .94 : 1e9), hi = Math.max(...s, faixa ? faixa[1] : 0) * 1.015
  const x1 = w - fw - (faixa ? axis : R), X = i => L + (x1 - L) * i / (n - 1), Y = v => T + (h - T - B) * (1 - (v - lo) / (hi - lo))
  let o = ''
  for (const t of ticks(lo, hi, 4)) o += `<path class="g" d="M${L} ${p(Y(t))}H${w - axis}"/><text x="${w - 2}" y="${p(Y(t)) + 4}" text-anchor="end">${num(t, t < 10 ? 1 : 0)}</text>`
  meses.forEach((m, i) => { const x = L + (x1 - L) * (i + .5) / meses.length; o += `<text x="${p(x)}" y="${h - 6}" text-anchor="middle">${m}</text>` })
  if (faixa) {
    const xe = w - axis - 4, k = 14, up = [], dn = []
    for (let i = 0; i <= k; i++) { const f = Math.sqrt(i / k), x = x1 + (xe - x1) * i / k; up.push([x, Y(ult + (faixa[1] - ult) * f)]); dn.push([x, Y(ult + (faixa[0] - ult) * f)]) }
    const P = a => a.map((q, i) => (i ? 'L' : 'M') + p(q[0]) + ' ' + p(q[1])).join('')
    o += `<path d="${P(up)}L${[...dn].reverse().map(q => p(q[0]) + ' ' + p(q[1])).join('L')}Z" fill="var(--ic-band)"/><path d="${P(up)}M${P(dn).slice(1)}" fill="none" stroke="var(--ic-band-edge)" stroke-width="2"/>`
    o += `<path d="M${p(x1)} ${T}V${h - B}" stroke="var(--ic-text-3)" stroke-width="1.5" stroke-dasharray="6 4"/>`
    o += `<text class="strong" x="${xe}" y="${p(up.at(-1)[1]) - 8}" text-anchor="end">${num(faixa[1], faixa[1] > 1000 ? 0 : 2)}</text><text class="strong" x="${xe}" y="${p(dn.at(-1)[1]) + 17}" text-anchor="end">${num(faixa[0], faixa[0] > 1000 ? 0 : 2)}</text>`
    o += `<text x="${p((x1 + xe) / 2)}" y="${h - 6}" text-anchor="middle">${prazo || (faixa[2] === 63 ? 'próx. 3 meses' : faixa[2] === 21 ? 'próximo mês' : 'próx. semana')}</text>`
  }
  if (avancado) {
    const mm = (k) => s.map((_, i) => i < k - 1 ? null : s.slice(i - k + 1, i + 1).reduce((a, b) => a + b) / k)
    const c = 5, cw = (x1 - L) / (n / c)
    for (let i = 0; i + c <= n; i += c) { const a = s[i], b = s[i + c - 1], H = Math.max(...s.slice(i, i + c)) * 1.004, W = Math.min(...s.slice(i, i + c)) * .996, x = X(i + c / 2 - .5), up = b >= a, col = up ? 'var(--ic-up)' : 'var(--ic-down)'
      o += `<path d="M${p(x)} ${p(Y(H))}V${p(Y(W))}" stroke="${col}"/><rect x="${p(x - cw * .32)}" y="${p(Y(Math.max(a, b)))}" width="${p(cw * .64)}" height="${p(Math.max(1.5, Math.abs(Y(a) - Y(b))))}" fill="${up ? 'var(--ic-surface)' : col}" stroke="${col}"/>` }
    for (const [k, col, da] of [[20, 'var(--ic-c2)', ''], [50, 'var(--ic-c3)', '6 3']]) { const m = mm(k); o += `<path fill="none" stroke="${col}" stroke-width="2" stroke-dasharray="${da}" d="${m.map((v, i) => v ? (m[i - 1] ? 'L' : 'M') + p(X(i)) + ' ' + p(Y(v)) : '').join('')}"/>` }
  } else o += `<path d="${line(s, X, Y)}" fill="none" stroke="var(--ic-line)" stroke-width="2" stroke-linejoin="round"/>`
  o += `<circle cx="${p(X(n - 1))}" cy="${p(Y(ult))}" r="5" fill="var(--ic-line)" stroke="var(--ic-surface)" stroke-width="2"/>`
  return `<svg class="chart" viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="${rot}: preço dos últimos 12 meses, de ${num(s[0])} a ${num(ult)} reais${faixa ? `, e faixa provável de ${num(faixa[0])} a ${num(faixa[1])} reais` : ''}">${o}</svg>`
}

export function ifr({ s, w, h = 90 }) {
  const n = s.length, k = 14, d = s.map((v, i) => i ? v - s[i - 1] : 0), r = d.map((_, i) => { if (i < k) return null; const j = d.slice(i - k + 1, i + 1), g = j.reduce((a, b) => a + Math.max(b, 0), 0), q = j.reduce((a, b) => a + Math.max(-b, 0), 0); return 100 * g / (g + q || 1) })
  const x1 = w - Math.round(w * .24) - 44, X = i => 4 + (x1 - 4) * i / (n - 1), Y = v => 6 + (h - 12) * (1 - v / 100)
  return `<svg class="chart" viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Índice de força relativa de 14 pregões, hoje em 61">${[30, 70].map(t => `<path class="g" d="M4 ${Y(t)}H${w - 44}"/><text x="${w - 2}" y="${Y(t) + 4}" text-anchor="end">${t}</text>`).join('')}<path fill="none" stroke="var(--ic-c1)" stroke-width="1.5" d="${r.map((v, i) => v === null ? '' : (r[i - 1] == null ? 'M' : 'L') + p(X(i)) + ' ' + p(Y(v))).join('')}"/></svg>`
}

/** Carteira, CDI e Ibovespa partindo de 100, um eixo só. */
export function desempenho({ perf, w, h = 320, meses }) {
  const ser = [['Sua carteira', perf.carteira, 1, ''], ['CDI', perf.cdi, 2, '7 4'], ['Ibovespa', perf.ibov, 3, '2 4']]
  const all = ser.flatMap(x => x[1]), lo = Math.min(...all) - 1, hi = Math.max(...all) + 1, R = w < 500 ? 78 : 126, B = 26, T = 10
  const n = 250, X = i => 40 + (w - R - 40) * i / (n - 1), Y = v => T + (h - T - B) * (1 - (v - lo) / (hi - lo))
  let o = ''
  for (const t of ticks(lo - 100, hi - 100, 5)) o += `<path class="g" ${t === 0 ? 'style="stroke:var(--ic-border-strong)"' : ''} d="M40 ${p(Y(t + 100))}H${w - R}"/><text x="34" y="${p(Y(t + 100)) + 4}" text-anchor="end">${t > 0 ? '+' : t < 0 ? '−' : ''}${Math.abs(t)}%</text>`
  meses.forEach((m, i) => { o += `<text x="${p(40 + (w - R - 40) * (i + .5) / meses.length)}" y="${h - 6}" text-anchor="middle">${m}</text>` })
  for (const [nm, s, c, da] of [...ser].reverse()) {
    o += `<path fill="none" stroke="var(--ic-c${c})" stroke-width="${c === 1 ? 3 : 2}" stroke-dasharray="${da}" stroke-linejoin="round" d="${line(s, X, Y)}"/><circle cx="${p(X(n - 1))}" cy="${p(Y(s.at(-1)))}" r="4.5" fill="var(--ic-c${c})" stroke="var(--ic-surface)" stroke-width="2"/>`
  }
  const ys = ser.map(x => Y(x[1].at(-1))); if (ys[0] - ys[1] < 34) { ys[1] -= (34 - ys[0] + ys[1]) / 2; ys[0] = ys[1] + 34 }
  ser.forEach(([nm, s], i) => { o += `<text class="strong" x="${w - R + 10}" y="${p(ys[i]) - 1}">${w < 500 && i === 0 ? 'Carteira' : nm}</text><text x="${w - R + 10}" y="${p(ys[i]) + 14}">${num(s.at(-1) - 100, 1).replace(/^/, s.at(-1) > 100 ? '+' : '')}%</text>` })
  return `<svg class="chart" viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Rendimento em 2026: sua carteira mais 11,8%, CDI mais 13,9%, Ibovespa mais 3,2%">${o}</svg>`
}

export function colunas({ d, w, h = 200 }) {
  const hi = 240, B = 24, T = 18, X = i => 34 + (w - 34) * (i + .5) / d.length, Y = v => T + (h - T - B) * (1 - v / hi), bw = Math.min(24, (w - 34) / d.length * .6)
  let o = [0, 100, 200].map(t => `<path class="g" d="M34 ${p(Y(t))}H${w}"/><text x="28" y="${p(Y(t)) + 4}" text-anchor="end">${t}</text>`).join('')
  d.forEach(([m, v], i) => { const x = X(i) - bw / 2, y = Y(v), b = Y(0); o += `<path fill="var(--ic-c1)" d="M${p(x)} ${p(b)}V${p(y + 4)}q0 -4 4 -4h${p(bw - 8)}q4 0 4 4V${p(b)}Z"/><text x="${p(X(i))}" y="${h - 6}" text-anchor="middle">${w < 500 ? m[0].toUpperCase() : m}</text>${v > 180 ? `<text class="strong" x="${p(X(i))}" y="${p(y) - 6}" text-anchor="middle">${v}</text>` : ''}` })
  return `<svg class="chart" viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Proventos recebidos por mês em 2026, em reais">${o}</svg>`
}
