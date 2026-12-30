// Dados de EXEMPLO. Nenhum número aqui é cotação real.
export const brl = (v, d = 2) => (v < 0 ? '−' : '') + 'R$ ' + num(Math.abs(v), d)
export const num = (v, d = 2) => (v < 0 ? '−' : '') + Math.abs(v).toFixed(d).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.')
export const pct = (v, d = 2) => (v > 0 ? '+' : v < 0 ? '−' : '') + num(Math.abs(v), d) + '%'

const T = { acao: 'Ação', fii: 'FII', etf: 'ETF', bdr: 'BDR' }
export const pos = [
  ['ITUB4', 'Itaú Unibanco', 'acao', 200, 31.80, 38.42, 1.12],
  ['HGLG11', 'Pátria Log', 'fii', 35, 158.40, 162.30, 0.21],
  ['BOVA11', 'iShares Ibovespa', 'etf', 40, 118.70, 141.90, 0.58],
  ['WEGE3', 'WEG', 'acao', 120, 38.90, 47.15, 1.94],
  ['KNCR11', 'Kinea Rendimentos', 'fii', 50, 101.20, 104.86, 0.08],
  ['PETR4', 'Petrobras', 'acao', 150, 33.10, 31.06, -2.14],
  ['AAPL34', 'Apple', 'bdr', 60, 52.30, 71.44, 0.73],
].map(([s, n, t, q, pm, p, d]) => ({ s, n, t, tipo: T[t], q, pm, p, d, v: q * p, res: (p / pm - 1) * 100, dia: q * p - (q * p) / (1 + d / 100) }))
export const total = pos.reduce((a, x) => a + x.v, 0)
export const dia = pos.reduce((a, x) => a + x.dia, 0)
export const diaPct = dia / (total - dia) * 100
export const custo = pos.reduce((a, x) => a + x.q * x.pm, 0)
pos.forEach(x => x.w = x.v / total * 100)
pos.sort((a, b) => b.v - a.v)
export const tipos = [['acao', 'Ações', 1], ['fii', 'FIIs', 2], ['etf', 'ETFs', 3], ['bdr', 'BDRs', 4]].map(([k, n, c]) => ({ n, c, w: pos.filter(p => p.t === k).reduce((a, p) => a + p.w, 0) }))
export const ano = { carteira: 11.8, cdi: 13.9, ibov: 3.2 }

function rng(s) { return () => (s = (s * 16807) % 2147483647) / 2147483647 }
/** Caminho aleatório com começo e fim fixos e uma queda em outubro, só para o desenho parecer um preço. */
export function serie(seed, ini, fim, n = 250, vol = 0.012, queda = 0.1) {
  const r = rng(seed), g = () => (r() + r() + r() + r() - 2) * vol
  let x = [0]; for (let i = 1; i < n; i++) x.push(x[i - 1] + g() - (i === Math.round(n * .82) ? queda : 0) + (i > n * .82 ? queda / (n * .18) * .8 : 0))
  const alvo = Math.log(fim / ini)
  return x.map((v, i) => ini * Math.exp(v + (alvo - x[n - 1]) * i / (n - 1)))
}
export const itub = serie(77, 31.2, 38.42, 250, .015, .13)
export const perf = { carteira: serie(12, 100, 111.8, 250, .0075, .12), cdi: Array.from({ length: 250 }, (_, i) => 100 * 1.139 ** (i / 249)), ibov: serie(31, 100, 103.2, 250, .011, .15) }
export const faixa = { '1 semana': [37.10, 39.80, 5], '1 mês': [35.90, 41.20, 21], '3 meses': [33.60, 44.10, 63] }

export const mercado = [
  ['PETR4', 'Petrobras', 'Ação', 31.06, -2.14, 'Média', '1,42 bi'], ['VALE3', 'Vale', 'Ação', 58.73, 0.86, 'Média', '1,18 bi'],
  ['ITUB4', 'Itaú Unibanco', 'Ação', 38.42, 1.12, 'Baixa', '864 mi'], ['BOVA11', 'iShares Ibovespa', 'ETF', 141.90, 0.58, 'Baixa', '731 mi'],
  ['BBAS3', 'Banco do Brasil', 'Ação', 24.18, -0.45, 'Média', '612 mi'], ['WEGE3', 'WEG', 'Ação', 47.15, 1.94, 'Média', '438 mi'],
  ['MGLU3', 'Magazine Luiza', 'Ação', 6.37, 5.29, 'Alta', '402 mi'], ['HGLG11', 'Pátria Log', 'FII', 162.30, 0.21, 'Baixa', '18,6 mi'],
]
export const altas = [['MGLU3', 'Magazine Luiza', 6.37, 5.29], ['CVCB3', 'CVC Brasil', 2.41, 4.33], ['USIM5', 'Usiminas', 5.88, 3.70], ['WEGE3', 'WEG', 47.15, 1.94]]
export const baixas = [['HAPV3', 'Hapvida', 3.12, -4.88], ['RAIL3', 'Rumo', 17.94, -3.06], ['PETR4', 'Petrobras', 31.06, -2.14], ['SUZB3', 'Suzano', 52.20, -1.75]]
export const proventosMes = [['jan', 71], ['fev', 64], ['mar', 188], ['abr', 66], ['mai', 142], ['jun', 69], ['jul', 73], ['ago', 211], ['set', 68], ['out', 70], ['nov', 126], ['dez', 96]]
