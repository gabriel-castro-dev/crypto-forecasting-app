// Abas Desempenho e Risco medindo a carteira toda. Usa as peças do visual final; o CSS próprio está em desempenho-risco/dr.css.
import { grande, pequena, faltando } from './dados-desempenho.mjs'
import { nomes } from './dados.mjs'
import { H } from './final.mjs'

const { ic, u, cls, pS, pct, rs, rsS } = H, NB = '\u00a0'
const novoNav = (h) => h
  .replace(/<a href="#">(<svg(?:(?!<\/svg>).)*<\/svg>)Mudanças<\/a>/s, `<a href="../noticias/noticias.html">${ic('newspaper', 26, 'bold')}Notícias</a>`)
  .replace(/(<nav class="bx">.*?)<a href="#">(<svg(?:(?!<\/svg>).)*<\/svg>)Perfil<\/a>/s, `$1<a href="../noticias/noticias-celular.html">${ic('newspaper', 24, 'bold')}Notícias</a>`)
const pagina = (o) => novoNav(H.pagina({ dir: 'final', ...o })).replace('href="final.css"', 'href="../final/final.css"><link rel="stylesheet" href="dr.css"').replace('direção FINAL, ', '')
const abas = (k) => `<nav class="abas" aria-label="Partes da carteira">${['O que tenho', 'Desempenho', 'Proventos', 'Risco', 'Vendas e imposto'].map((t) => `<a href="${t === 'Desempenho' ? 'desempenho' : t === 'Risco' ? 'risco' : '#'}.html"${t === k ? ' class="on" aria-current="page"' : ''}>${t}</a>`).join('')}</nav><script>document.querySelector(".cel .abas .on")?.scrollIntoView({ inline: "center", block: "nearest" })</script>`
const q = `<button class="aj" aria-label="O que é CDI">${ic('question', 18, 'bold')}</button>`

/* ---------- Desempenho ---------- */
const SER = [['Sua carteira', 'carteira', 'l1', 'k1'], ['No CDI', 'cdi', 'l2', 'k2'], ['No Ibovespa', 'ibov', 'l3', 'k4']]
const MES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
const grafico = (d, W, Hh, cel) => {
  const c = d.comp, n = c.dias.length - 1, L = cel ? 36 : 48, R = cel ? 6 : 14, passo = n > 100 ? 2 : 1, idx = c.dias.map((_, i) => i).filter((i) => i % passo === 0 || i === n)
  const vs = SER.flatMap(([, k]) => idx.map((i) => c.pct(c[k][i]))), a = Math.min(0, ...vs), b = Math.max(0, ...vs), p10 = 10 ** Math.floor(Math.log10((b - a) / 4)), st = [1, 2, 5, 10].map((k) => k * p10).find((k) => k >= (b - a) / 4.5)
  const lo = Math.floor(a / st + 0.35) * st > a ? a - st * 0.15 : Math.floor(a / st + 0.35) * st, hi = b + (b - a) * 0.05, x = (i) => L + (i * (W - L - R)) / n, y = (v) => 10 + (Hh - 40) * (1 - (v - lo) / (hi - lo)), g = []
  for (let k = Math.ceil(lo / st); k * st <= hi; k++) g.push(k * st)
  const meses = [...new Set(c.dias.slice(1).map((s) => s.slice(5, 7)))].map((m) => { const l = c.dias.map((s, i) => [s, i]).filter(([s, i]) => i && s.slice(5, 7) === m); return [MES[+m - 1], (l[0][1] + l.at(-1)[1]) / 2] })
  return `<svg class="hz" viewBox="0 0 ${W} ${Hh}" width="${W}" height="${Hh}" role="img" aria-label="Rendimento ${d.aria}: ${SER.map(([t, k]) => `${t.toLowerCase()} ${pS(c.pct(c[k].at(-1)))}`).join(', ')}">
${g.map((v) => `<line class="g${v === 0 ? ' z' : ''}" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text class="ax" x="${L - 8}" y="${y(v) + 5}" text-anchor="end">${u.num(v, 0)}%</text>`).join('')}
${[...SER].reverse().map(([, k, cl]) => `<path class="${cl}" d="${idx.map((i, j) => `${j ? 'L' : 'M'}${x(i).toFixed(1)},${y(c.pct(c[k][i])).toFixed(1)}`).join('')}"/><circle class="p${cl}" cx="${x(n)}" cy="${y(c.pct(c[k][n]))}" r="4.5"/>`).join('')}
${meses.map(([m, i], j) => (cel && meses.length > 6 && j % 2 ? '' : `<text class="ax" x="${x(i)}" y="${Hh - 6}" text-anchor="middle">${m}</text>`)).join('')}</svg>` }
const placar = (d) => `<dl class="pl">${SER.map(([t, k, , cor]) => { const v = d.comp[k].at(-1); return `<div><dt><i class="${cor}"></i>${t}${k === 'cdi' ? q : ''}</dt><dd><b${k === 'carteira' ? ` class="${cls(v)}"` : ''}>${rsS(v, 0)}</b><span>${pS(d.comp.pct(v))}</span></dd></div>` }).join('')}</dl>`
const contaR = (d) => `<section><h2 class="h2b">${d.conta.titulo}</h2><dl class="dd">${d.conta.linhas.map(([t, v, k]) => `<dt>${t}</dt><dd${k === 'r' ? ` class="${cls(v)}"` : ''}>${k ? rsS(v) : rs(v)}</dd>`).join('')}<dt class="tot">Vale hoje</dt><dd class="tot">${rs(d.total)}</dd></dl></section>`
const notaTipos = (d) => `<p class="ob">Conta a variação do preço, os juros e os proventos${d.periodo ? ', inclusive do que você já vendeu ou resgatou' : ''}. ${d.comp ? 'A porcentagem é sobre o dinheiro que esteve em cada tipo, em média.' : ''}</p>`
/** Até 3 tipos cabem ao lado do gráfico, em linhas; com mais, a faixa embaixo. */
const poucos = (d) => d.tipos.length <= 3
const tiposL = (d) => `<section class="ml"><h2 class="h2b">De onde veio esse rendimento</h2><ul class="tl2">${[...d.tipos].sort((a, b) => b.v - a.v).map((t) => `<li><span class="tk k-${t.id}">${nomes[t.id]}</span><small>${t.nota ?? pS(t.p)}</small><b class="${cls(t.v)}">${rsS(t.v)}</b></li>`).join('')}</ul>${notaTipos(d)}</section>`
const tipos = (d) => `<section class="ml"><h2>De onde veio esse rendimento</h2><div class="tipos">${[...d.tipos].sort((a, b) => b.v - a.v).map((t) => `<div><span class="tk k-${t.id}">${nomes[t.id]}</span><b class="${cls(t.v)}">${rsS(t.v)}</b><small>${t.nota ?? pS(t.p)}</small></div>`).join('')}</div>${notaTipos(d)}</section>`
const desempenho = (d, { cel, W = 830, Hh = 300 } = {}) => `<div class="cb2 cz"><div><h2>${d.titulo}</h2>${d.comp ? '<p>Quanto o mesmo dinheiro, aplicado nos mesmos dias, rendeu em cada lugar:</p>' : `<p>${d.semComp}</p><div class="ac"><button class="bt">Enviar a Posição</button><button class="bt s">Informar as taxas</button></div>`}</div>${d.periodo ? `<div class="tri" role="radiogroup" aria-label="Período">${['6 meses', '2026', '12 meses', 'Tudo'].map((t, i) => `<button role="radio" aria-checked="${i === 1}">${t}</button>`).join('')}</div>` : ''}</div>
${d.comp ? `<div class="g3 g3b"><div>${placar(d)}${grafico(d, cel ? 358 : W, cel ? 230 : Hh, cel)}<p class="ob">${d.curto ? `<b>${d.curto}</b> ` : ''}Depósito não conta como ganho. Tudo antes do imposto de renda, inclusive o CDI; ${d.isentos > 1 ? `suas ${d.isentas} não pagam` : `sua ${d.isentas} não paga`} esse imposto. <a class="lk" href="#">Ver como tabela</a></p>${d.fora ? `<p class="ob">${d.fora.t} <a class="lk" href="#">${d.fora.a}</a></p>` : ''}</div><div>${contaR(d)}${poucos(d) ? tiposL(d) : ''}</div></div>${poucos(d) ? '' : tipos(d)}` : `<div class="semc">${contaR(d)}${tiposL(d).replace(' class="ml"', '')}</div>`}`

/* ---------- Risco ---------- */
const quem = (d) => { const l = d.risco.quem, mx = Math.max(...l.map((i) => i[2])); return `<section class="qm"><h2 class="h2b">De quem depende o seu dinheiro</h2><div class="pe2 pe3">${l.map(([n, s, v, k]) => `<div><span><b>${n}</b><small>${s}</small></span><i><u class="k-${k}" style="width:${(v / mx) * 100}%"></u></i><b>${pct((v / d.total) * 100)}</b></div>`).join('')}</div><p class="ob">${d.risco.resto}${d.risco.setor ? ` ${d.risco.setor}` : ''}</p></section>` }
const fgc = (d) => { const f = d.risco.fgc; return `<section class="fg"><h2 class="h2b">Se um banco quebrar</h2><p class="ap">${f.frase.replaceAll('R$ ', 'R$' + NB)}</p><dl class="dd">${f.linhas.map(([t, s, v]) => `<dt>${t}<small>${s}</small></dt><dd>${rs(v)}</dd>`).join('')}</dl><p class="ob">Bancos do mesmo grupo dividem os R$${NB}250 mil, e o app não sabe quais são. <a class="lk" href="https://fgc.org.br/instituicoes-associadas-e-conglomerados">Ver os grupos no site do FGC</a></p></section>` }
const linha = (k, cod, t, s, fim) => `<li><span class="ci k-${k}">${cod}</span><div><h3>${t}</h3><p>${s}</p></div><strong>${fim}</strong></li>`
const volta = (d) => `<section class="vt2"><h2 class="h2b">Quando o dinheiro pode voltar</h2><ul class="ls">${d.risco.volta.map(([k, c, t, s, v]) => linha(k, c, t, s, `${rs(v, 0)}<small>${pct((v / d.total) * 100, 0)}</small>`)).join('')}</ul><p class="ob">Valores de hoje, antes do imposto. Alguns papéis deixam resgatar antes do vencimento, mas o arquivo da B3 não diz quais.</p></section>`
const cai = (d) => `<section class="ca"><h2 class="h2b">Se a bolsa cair</h2><ul class="ls">${d.risco.cai.map(([t, s, v, p], i) => linha('nada', i ? '1 ano' : 'Bolsa', t, s, `−${rs(v, 0)}<small>−${pct(p)}</small>`)).join('')}</ul><p class="ob">${d.risco.curto ?? 'Estimativas pelo passado. A próxima queda pode ser maior.'}</p></section>`
const risco = (d) => `<div class="cb2 um cz"><h2>${d.risco.frase}</h2><p>${d.risco.sub}</p></div>${d.risco.aviso ? `<p class="at" role="status">${ic('warning-circle', 20, 'bold')}<span>${d.risco.aviso[0]} <a class="lk" href="#">${d.risco.aviso[1]}</a></span></p>` : ''}
<div class="rk">${quem(d)}${fgc(d)}${volta(d)}${cai(d)}</div>`

/* ---------- telas ---------- */
const frase = (d, cel) => `<b class="${cls(d.res)}">${rsS(d.res)}</b> desde que você comprou${cel ? '.' : ` (${pS((d.res / d.aplicado) * 100)}).`}`
const pc = (aba, corpo) => (d, { tema = 'claro', classe = '', ...o } = {}) => pagina({ titulo: aba, tema, classe: `tl ${classe}`, corpo: `<div class="app">${H.trilho(1)}<main>${H.topo(d, `<button class="bt">${ic('plus', 18, 'bold')}Adicionar</button>`)}${H.valor(d, frase(d))}${abas(aba)}${corpo(d, o)}</main></div>` })
const cel = (aba, corpo) => (d) => pagina({ titulo: `${aba} no celular`, classe: 'cel tl', corpo: `<main>${H.topo(d, `<button class="rd ad" aria-label="Adicionar">${ic('plus', 22, 'bold')}</button>`)}${H.valor(d, frase(d, 1), true)}${abas(aba)}${corpo(d, { cel: true })}</main>${H.barra(1)}` })
const D = pc('Desempenho', desempenho), R = pc('Risco', risco)
export default {
  'desempenho': D(grande), 'desempenho-escuro': D(grande, { tema: 'escuro' }), 'desempenho-1920': D(grande, { classe: 'big', W: 1000, Hh: 330 }), 'desempenho-celular': cel('Desempenho', desempenho)(grande),
  'desempenho-pequena': D(pequena), 'desempenho-pequena-celular': cel('Desempenho', desempenho)(pequena), 'desempenho-faltando': D(faltando),
  'risco': R(grande), 'risco-escuro': R(grande, { tema: 'escuro' }), 'risco-1920': R(grande, { classe: 'big' }), 'risco-celular': cel('Risco', risco)(grande),
  'risco-pequena': R(pequena), 'risco-pequena-celular': cel('Risco', risco)(pequena), 'risco-faltando': R(faltando),
}
