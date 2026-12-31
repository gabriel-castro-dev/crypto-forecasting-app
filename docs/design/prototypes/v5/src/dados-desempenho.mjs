// Desempenho e Risco com a carteira toda: carteiras inventadas e as contas do plano (docs/fases/2026-12-31-desempenho-e-risco.md).
import { grande as G } from './dados-final.mjs'
import { c2, rf, bolsa, fundo } from './dados.mjs'

const DIA = 86400000, d8 = (s) => Date.parse(s + 'T00:00Z'), HOJE = '2026-12-30'
const uteis = (de, ate = HOJE) => { const l = []; for (let t = d8(de); t <= d8(ate); t += DIA) if (new Date(t).getUTCDay() % 6) l.push(new Date(t).toISOString().slice(0, 10)); return l }
const sorte = (s) => () => { s = (s * 1664525 + 1013904223) % 4294967296; return s / 4294967296 - 0.5 }
const CDI = 1.1425 ** (1 / 252) - 1
const soma = (l, k) => c2(l.reduce((s, i) => s + (i[k] ?? 0), 0))

/** Rendimento do mesmo dinheiro, nos mesmos dias, em um índice. `indice`: valor em cada dia. */
const mesmoDinheiro = (dias, inicio, movs, indice) => { let v = inicio, r = 0; return dias.map((d, i) => { if (i) { const j = v * (indice[i] / indice[i - 1] - 1); v += j; r += j } for (const [q, x] of movs) if (q === d) v += x; return r }) }
/** Dinheiro que esteve rendendo, em média (Dietz modificado). */
const capital = (dias, inicio, movs) => inicio + movs.reduce((s, [q, x]) => s + x * (1 - dias.indexOf(q) / (dias.length - 1)), 0)
/** Liga pontos conhecidos com um passeio que passa por eles. */
const ponte = (dias, pontos, sigma, r) => { const out = dias.map(() => 0); let a = 0
  for (const [q, v] of pontos) { const b = dias.indexOf(q), n = b - a, w = [0]; for (let i = 1; i <= n; i++) w.push(w[i - 1] + r() * sigma)
    for (let i = 1; i <= n; i++) out[a + i] = out[a] + ((v - out[a]) * i) / n + w[i] - (w[n] * i) / n; a = b }
  return out }

const compara = ({ dias, inicio, movs, rendeu, ibov }) => {
  const cap = capital(dias, inicio, movs), cdi = mesmoDinheiro(dias, inicio, movs, dias.map((_, i) => (1 + CDI) ** i)), ib = mesmoDinheiro(dias, inicio, movs, ibov)
  return { dias, capital: cap, carteira: rendeu, cdi, ibov: ib, pct: (v) => (v / cap) * 100 } }

/* ---------- carteira grande, 2026 ---------- */
const inicio = c2(G.ano.inicio), dias = ['2025-12-31', ...uteis('2026-01-02')], r = sorte(11)
const fimDoMes = (m) => dias.filter((d) => d.startsWith(`2026-${String(m).padStart(2, '0')}`)).at(-1), noMeio = (m) => dias.find((d) => d >= `2026-${String(m).padStart(2, '0')}-10`)
const LIG = 5000 // sem taxa: o dinheiro dela sai da comparação no dia da aplicação
const movs = G.meses.flatMap((m, i) => [...(m.colocou ? [[noMeio(i + 1), m.colocou]] : []), [fimDoMes(i + 1), -[104, 101, 187, 101, 142, 101, 101, 214, 101, 101, 118, 163][i]]])
let ac = 0
const rendeuG = ponte(dias, G.meses.map((m, i) => [fimDoMes(i + 1), (ac = c2(ac + m.rendeu))]), 520, r)
const ibovG = ponte(dias, [2.6, 0.4, 3.1, 2.2, 4.9, 1.2, 4.4, 2.1, 4.6, 8.3, 5.2, 6.9].map((v, i) => [fimDoMes(i + 1), v]), 2.4, r).map((v) => 100 + v)
const compG = compara({ dias, inicio: inicio - LIG, movs, rendeu: rendeuG, ibov: ibovG })
const quota = [['rf', 3104, 0.333], ['acoes', 3839, 0.226], ['etfs', 1498, 0.116], ['fiis', 846, 0.16], ['fundos', 505, 0.132], ['bdrs', 412, 0.033]]
export const grande = { ...G, comp: compG, titulo: 'Em 2026, sua carteira rendeu mais que o CDI e o Ibovespa', aria: 'em 2026', periodo: true,
  conta: { titulo: 'O ano em reais', linhas: [['Valia em 31/12/2025', inicio, ''], ['Você colocou', G.ano.colocou, '+'], ['Rendeu', G.ano.rendeu, 'r'], ['Proventos que foram para o banco', -G.ano.proventos, '-']] },
  tipos: quota.map(([id, v, q]) => ({ id, v, p: (v / (compG.capital * q)) * 100 })),
  fora: { t: 'A LIG Banco Serrano ainda não tem taxa. Ela conta pelo valor aplicado e fica fora da comparação.', a: 'Informar a taxa' }, isentas: 'LCI', isentos: 1,
  risco: {
    frase: '21,4% do seu dinheiro depende do Banco Serrano', sub: 'Está em dois papéis dele: um CDB e uma LIG.',
    quem: [['Banco Serrano', 'CDB e LIG', 18486.2, 'rf'], ['Banco Litoral', 'LCI', 8641.77, 'rf'], ['Itaú Unibanco', 'ITUB4', 7684, 'acoes'], ['Kinea Rendimentos', 'KNCR11', 6258, 'fiis'], ['Governo federal', 'Tesouro IPCA+ 2035', 6248.9, 'rf'], ['Pátria Log', 'HGLG11', 5511.8, 'fiis']],
    resto: 'Mais 3 empresas, com até 6,1% cada uma. ETFs e fundos são 24,0% da carteira e ficam fora desta lista: cada um já reúne muitos papéis.', setor: 'Na bolsa, o setor que mais pesa é Bancos, com 18,6%.',
    fgc: { frase: 'O FGC devolve até R$ 250 mil por banco, já com os juros. Nenhum dos seus 2 bancos passa disso.', linhas: [['Com garantia do FGC', 'CDB Banco Serrano e LCI Banco Litoral', 22127.97], ['Garantido pelo governo federal', 'Tesouro IPCA+ 2035', 6248.9], ['Fora do FGC', 'LIG Banco Serrano', 5000]] },
    volta: [['nada', 'Já', 'Bolsa e Tesouro', 'Dá para vender em dia útil, pelo preço do dia. Ele pode ser menor que o que você pagou.', 47495.34], ['rf', '2027', '2 papéis vencem', 'LCI Banco Litoral em 22/01 e CDB Banco Serrano em 14/06.', 22127.97], ['rf', '2028', '1 papel vence', 'LIG Banco Serrano em 10/03.', 5000], ['fundos', 'Fundos', 'Depende de cada fundo', 'O prazo está no regulamento.', 11746.83]],
    cai: [['Se o Ibovespa cair 10%', 'Sua carteira costuma cair isto, pelos últimos 12 meses. Renda fixa entra parada.', 2650, 3.1], ['Maior queda em 12 meses', 'De 4 a 26 de junho, já recuperada. O valor é o de uma queda igual hoje.', 2070, 2.4]],
  } }

/* ---------- carteira pequena: 1 ETF, 1 fundo, 7 papéis de renda fixa, dois meses ---------- */
const nova_ = [
  [rf('LCI', 'Banco Litoral', '92% do CDI', '10/08/2027', '', 0, 1800, 1837.42), '2026-11-03'], [rf('CDB', 'Banco Serrano', '102% do CDI', '18/08/2027', '', 0, 1500, 1532.6), '2026-11-03'],
  [rf('CDB', 'Banco Aurora', '105% do CDI', '03/03/2028', '', 0, 1200, 1222.84), '2026-11-12'], [rf('LCA', 'Banco Litoral', '90% do CDI', '24/11/2027', '', 0, 1000, 1011.94), '2026-11-24'],
  [rf('CDB', 'Vale Verde', null, '20/07/2028', '', 0, 900, 900, 'custo'), '2026-12-01'], [rf('LIG', 'Banco Serrano', null, '08/12/2028', '', 0, 800, 800, 'custo'), '2026-12-08'],
  [rf('Tesouro Selic 2029', 'Tesouro Nacional', 'Selic + 0,05%', '01/03/2029', '', 0, 700, 710.61), '2026-11-19'],
  [bolsa('etfs', 'BOVA11', 'Ibovespa', 12, 146.3, 141.72, 0.21), '2026-11-17'], [fundo('Litoral Crédito Privado', 'Renda fixa', 814.8501, 1.7483102, '28/12', 1400, ''), '2026-11-10']]
const base = { preco: G.preco, precoCurto: G.precoCurto, novos: 1 }
const monta = (l) => { const itens = l.map(([i]) => i), total = soma(itens, 'valor'), aplicado = soma(itens, 'aplicado'); return { ...base, itens, total, aplicado, res: c2(total - aplicado) } }
const diasN = ['2026-11-02', ...uteis('2026-11-03')], rn = sorte(5)
const pequenaBase = monta(nova_), movN = nova_.filter(([i]) => i.basis !== 'custo').map(([i, q]) => [q, i.aplicado])
const ibovN = ponte(diasN, [['2026-11-17', 1.9], ['2026-12-10', -2.6], [HOJE, -1.3]], 1.6, rn).map((v) => 100 + v)
const etf = ponte(diasN, [['2026-11-17', 0], ['2026-12-10', -78], [HOJE, soma([nova_[7][0]], 'res')]], 26, rn), outros = pequenaBase.res - nova_[7][0].res
const resto = mesmoDinheiro(diasN, 0, movN.filter(([, x]) => x !== 1755.6), diasN.map((_, i) => (1 + CDI) ** i))
const compN = compara({ dias: diasN, inicio: 0, movs: movN, rendeu: resto.map((v, i) => (v / resto.at(-1)) * outros + etf[i]), ibov: ibovN })
const v = (n) => nova_[n][0].valor, capRf = capital(diasN, 0, movN.filter(([, x]) => ![1755.6, 1400].includes(x)))
export const pequena = { ...pequenaBase, comp: compN, titulo: 'Desde 03/11, sua carteira rendeu menos que o CDI e mais que o Ibovespa', aria: 'desde 03/11/2026', curto: 'São só 2 meses de história: essa diferença ainda diz pouco.',
  conta: { titulo: 'Desde 03/11/2026, em reais', linhas: [['Você colocou', pequenaBase.aplicado, ''], ['Rendeu', pequenaBase.res, 'r']] },
  tipos: [['rf', soma(nova_.slice(0, 7).map(([i]) => i), 'res'), capRf], ['fundos', nova_[8][0].res, capital(diasN, 0, [['2026-11-10', 1400]])], ['etfs', nova_[7][0].res, capital(diasN, 0, [['2026-11-17', 1755.6]])]].map(([id, x, c]) => ({ id, v: x, p: (x / c) * 100 })),
  fora: { t: 'CDB Vale Verde e LIG Banco Serrano ainda não têm taxa. Eles contam pelo valor aplicado e ficam fora da comparação.', a: 'Informar as taxas' }, isentas: 'LCI e LCA', isentos: 2,
  risco: {
    frase: '25,6% do seu dinheiro depende do Banco Litoral', sub: 'Está em dois papéis dele: uma LCI e uma LCA.',
    quem: [['Banco Litoral', 'LCI e LCA', c2(v(0) + v(3)), 'rf'], ['Banco Serrano', 'CDB e LIG', c2(v(1) + v(5)), 'rf'], ['Banco Aurora', 'CDB', v(2), 'rf'], ['Vale Verde', 'CDB', v(4), 'rf'], ['Governo federal', 'Tesouro Selic 2029', v(6), 'rf']],
    resto: 'BOVA11 e o seu fundo são 28,1% da carteira e ficam fora desta lista: cada um já reúne muitos papéis.',
    fgc: { frase: 'O FGC devolve até R$ 250 mil por banco, já com os juros. Nenhum dos seus 4 bancos passa disso.', linhas: [['Com garantia do FGC', '3 CDBs, LCI e LCA', c2(v(0) + v(1) + v(2) + v(3) + v(4))], ['Garantido pelo governo federal', 'Tesouro Selic 2029', v(6)], ['Fora do FGC', 'LIG Banco Serrano', v(5)]] },
    volta: [['nada', 'Já', 'BOVA11 e Tesouro Selic 2029', 'Dá para vender em dia útil, pelo preço do dia. Ele pode ser menor que o que você pagou.', c2(v(7) + v(6))], ['rf', '2027', '3 papéis vencem', 'LCI Banco Litoral em 10/08, CDB Banco Serrano em 18/08 e LCA Banco Litoral em 24/11.', c2(v(0) + v(1) + v(3))], ['rf', '2028', '3 papéis vencem', 'CDB Banco Aurora em 03/03, CDB Vale Verde em 20/07 e LIG Banco Serrano em 08/12.', c2(v(2) + v(4) + v(5))], ['fundos', 'Fundo', 'Depende do fundo', 'O prazo está no regulamento.', v(8)]],
    cai: [['Se o Ibovespa cair 10%', 'BOVA11 costuma cair junto. Renda fixa entra parada; o fundo, com menos de 60 dias de cotas, também.', 170, 1.5]],
    curto: 'A maior queda da sua carteira aparece aqui depois de 60 pregões, cerca de 3 meses.',
  } }

/* ---------- a mesma carteira logo depois de enviar só a Movimentação: sem taxa, vencimento nem dois dos bancos ---------- */
const soMov = nova_.map(([i, q]) => [i.classe === 'rf' && i.cod !== 'Tesouro Selic 2029' ? { ...i, valor: i.aplicado, res: null, basis: 'custo', nome: ['LCI', 'LCA'].includes(i.cod) ? null : i.nome } : i, q]), f = monta(soMov), w = (n) => soMov[n][0].valor
export const faltando = { ...f, titulo: 'Falta a taxa de 6 papéis para comparar com o CDI', semComp: 'Eles são 65% da carteira e contam pelo valor aplicado, como se não tivessem rendido nada. A planilha de Posição da B3 costuma trazer o que falta, sem você digitar.',
  conta: { titulo: 'Desde 03/11/2026, em reais', linhas: [['Você colocou', f.aplicado, ''], ['Rendeu, sem os 6 papéis', f.res, 'r']] },
  tipos: [{ id: 'rf', v: w(6) - 700, nota: 'só o Tesouro Selic' }, ...pequena.tipos.slice(1)],
  risco: {
    frase: '20,8% do seu dinheiro depende do Banco Serrano', sub: 'Isso pode mudar: em 2 papéis, o arquivo não diz qual é o banco.', aviso: ['Faltam o vencimento de 6 papéis e o banco de 2. Os dois costumam vir na planilha de Posição da B3.', 'Enviar a Posição'],
    quem: [['Banco Serrano', 'CDB e LIG', c2(w(1) + w(5)), 'rf'], ['Banco Aurora', 'CDB', w(2), 'rf'], ['Vale Verde', 'CDB', w(4), 'rf'], ['Governo federal', 'Tesouro Selic 2029', w(6), 'rf'], ['Banco não informado', 'LCI e LCA', c2(w(0) + w(3)), 'nada']],
    resto: 'BOVA11 e o seu fundo são 28,3% da carteira e ficam fora desta lista: cada um já reúne muitos papéis.',
    fgc: { frase: 'O FGC devolve até R$ 250 mil por banco, já com os juros. Nenhum banco que conhecemos passa disso.', linhas: [['Com garantia do FGC', '3 CDBs, LCI e LCA', c2(w(0) + w(1) + w(2) + w(3) + w(4))], ['Garantido pelo governo federal', 'Tesouro Selic 2029', w(6)], ['Fora do FGC', 'LIG Banco Serrano', w(5)]] },
    volta: [['nada', 'Já', 'BOVA11 e Tesouro Selic 2029', 'Dá para vender em dia útil, pelo preço do dia. Ele pode ser menor que o que você pagou.', c2(w(7) + w(6))], ['fundos', 'Fundo', 'Depende do fundo', 'O prazo está no regulamento.', w(8)], ['nada', 'Sem data', '6 papéis sem vencimento', '3 CDBs, LCI, LCA e LIG.', 7200]],
    cai: pequena.risco.cai, curto: pequena.risco.curto,
  } }

if (process.argv[1]?.endsWith('dados-desempenho.mjs')) for (const [n, x] of Object.entries({ grande, pequena, faltando })) {
  const s = (l) => c2(l.reduce((a, b) => a + b, 0)), q = x.risco
  console.log(n, 'total', x.total, 'conta', s(x.conta.linhas.map((l) => l[1])), 'tipos', s(x.tipos.map((t) => t.v)), 'rendeu', x.conta.linhas.find((l) => l[2] === 'r')[1], 'volta', s(q.volta.map((l) => l[4])), 'maior', (q.quem[0][2] / x.total) * 100)
  if (x.comp) console.log('  capital', x.comp.capital | 0, ['carteira', 'cdi', 'ibov'].map((k) => `${k} ${x.comp[k].at(-1).toFixed(2)} (${x.comp.pct(x.comp[k].at(-1)).toFixed(2)}%)`).join(', '), 'tipos %', x.tipos.map((t) => t.p.toFixed(1)).join(' '))
}
