// Direção A, Horizonte: uma linha do tempo só, com o sol da marca em "hoje".
import * as d from './dados.mjs'
import { ic, rs, rsS, num, nS, pct, pS, mil, cls, marca, pagina } from './util.mjs'

const X = { ymin: 56000, ymax: 99000 }
export function horizonte({ H, L, col, R, n, compacto }) {
  const past = d.meses.slice(-n), W = L + col * (n + 3) + R
  const x = (i) => L + col * (i + 0.5), y = (v) => 10 + (H - 20) * (1 - (v - X.ymin) / (X.ymax - X.ymin))
  const p1 = d.proj[0], p3 = d.proj[1], h = past.length - 1, x0 = x(h), y0 = y(d.total)
  const curva = (a, b) => { const x1 = x(h + 1), x3 = x(h + 3); return `C${x0 + col * 0.35},${y0 + (y(a) - y0) * 0.55} ${x1 - col * 0.3},${y(a) - (y(b) - y(a)) * 0.12} ${x1},${y(a)} S${x3 - col * 0.7},${y(b) - (y(b) - y(a)) * 0.22} ${x3},${y(b)}` }
  const rev = (k) => `M${x0},${y0}${curva(p1[k], p3[k])}`
  const linha = past.map((m, i) => `${i ? 'L' : 'M'}${x(i)},${y(m.valor)}`).join('')
  const apl = past.map((m, i) => `${x(i)},${y(m.aplicado)}`)
  const gr = [60, 70, 80, 90]
  const fim = x(h + 3)
  return `<svg class="hz" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Valor da carteira de ${past[0].mes} até hoje e faixa provável até 30 de março de 2027">
  <defs><linearGradient id="luz" x1="0" x2="1"><stop offset="0" stop-color="#FFCE6B" stop-opacity=".95"/><stop offset="1" stop-color="#F5B83D" stop-opacity=".42"/></linearGradient></defs>
  ${gr.map((g) => `<line class="g" x1="${L}" x2="${L + col * (n + 3)}" y1="${y(g * 1000)}" y2="${y(g * 1000)}"/><text class="ax" x="${L - (compacto ? 8 : 12)}" y="${y(g * 1000) + 4}" text-anchor="end">${g} mil</text>`).join('')}
  <path class="ganho" d="${linha}L${x0},${y(past[h].aplicado)}L${apl.reverse().join('L')}Z"/>
  <polyline class="apl" points="${past.map((m, i) => `${x(i)},${y(m.aplicado)}`).join(' ')}"/>
  <path class="val" d="${linha}"/>
  <path class="cone" d="M${x0},${y0}${curva(p1.max, p3.max)}L${fim},${y(p3.min)}S${x(h + 1) + col * 0.7},${y(p1.min) + 6} ${x(h + 1)},${y(p1.min)}S${x0 + col * 0.4},${y0 + (y(p1.min) - y0) * 0.6} ${x0},${y0}Z"/>
  <path class="borda" d="${rev('max')}"/><path class="borda" d="${rev('min')}"/><path class="meio" d="${rev('meio')}"/>
  <line class="lh" x1="${x0}" x2="${x0}" y1="0" y2="${H}"/>
  ${past.slice(0, -1).map((m, i) => `<circle class="pt" cx="${x(i)}" cy="${y(m.valor)}" r="3.5"/>`).join('')}
  <text class="hj" x="${x0 - 9}" y="${H - 8}" text-anchor="end">hoje</text><circle class="halo" cx="${x0}" cy="${y0}" r="20"/><circle class="sol" cx="${x0}" cy="${y0}" r="11"/>
  ${compacto
    ? `<text class="fx" x="${fim + 6}" y="${y(p3.max) + 5}">${mil(p3.max)}</text><text class="fx" x="${fim + 6}" y="${y(p3.min) + 5}">${mil(p3.min)}</text>`
    : `<text class="nm" x="${x(2) - 20}" y="${y(past[2].valor) - 20}" text-anchor="end">O que você tem</text><text class="nm2" x="${x(4) + 14}" y="${y(past[4].aplicado) + 26}">O que você colocou</text>
    ${[[`Se subir, ${pS(p3.pMax)}`, 'max', -16], [`No meio, ${pS(p3.pMeio)}`, 'meio', 0], [`Se cair, ${pS(p3.pMin)}`, 'min', 20]].map(([t, k, dy]) => `<text class="fl" x="${fim + 16}" y="${y(p3[k]) - 4 + dy}">${t}</text><text class="fx" x="${fim + 16}" y="${y(p3[k]) + 13 + dy}">${rs(p3[k] / 1000, 1)} mil</text>`).join('')}`}
  </svg>`
}

const nav = [['house', 'Início', 'a-inicio'], ['wallet', 'Carteira', 'a-carteira'], ['compass', 'Descobrir'], ['receipt', 'Ordens'], ['scales', 'Mudanças']]
const lateral = (at) => `<aside class="lat"><div class="logo">${marca('horizontal-escuro.svg')}</div><nav>${nav.map(([i, t, h], k) => `<a href="${h ? h + '.html' : '#'}"${k === at ? ' class="on" aria-current="page"' : ''}>${ic(i, 21, k === at ? 'fill' : 'regular')}${t}</a>`).join('')}</nav><div class="pe"><a href="#">${ic('moon', 19)}Tema escuro</a><a href="#">${ic('user', 19)}Marina Duarte</a></div></aside>`
const topo = (sino) => `<div class="topo"><button class="cart">Longo prazo ${ic('caret-down', 16, 'bold')}</button><label class="busca">${ic('magnifying-glass', 18)}<span>Buscar ação, fundo, título</span></label><button class="sino${sino ? ' ab' : ''}" aria-label="${d.novos} avisos novos">${ic('bell', 22, sino ? 'fill' : 'regular')}<b>${d.novos}</b></button></div>`
const valor = (extra = '') => `<div class="valor"><h1>${rs(d.total)}</h1><button class="olho" aria-label="Ocultar valores">${ic('eye', 20)}</button></div><p class="frase"><b>${rsS(d.hoje)} hoje</b> (${pS((d.hoje / d.total) * 100, 2)}). ${extra}</p>`
const quando = `Bolsa às 14:05, com atraso de 15 min. Renda fixa e fundos: valor de 29/12.`

const faixaClasses = () => `<div class="hori" role="img" aria-label="Peso de cada classe">${d.classes.map((c) => `<i class="k-${c.id}" style="flex:${c.peso}"></i>`).join('')}</div>`
const legenda = () => `<div class="cls">${d.classes.map((c) => `<a href="a-carteira.html#${c.id}"><span><i class="q k-${c.id}"></i>${c.nome}</span><b>${rs(c.valor)}</b><small>${pct(c.peso)}</small></a>`).join('')}</div>`

const lead = (a) => a.dia ? `<span class="dt"><b>${a.dia}</b>${a.mes}</span>` : a.cod ? `<span class="dt cod">${a.cod}</span>` : `<span class="dt cod">Ordem</span>`
const aviso = (a) => `<li>${lead(a)}<div><h3>${a.titulo}</h3><p>${a.texto}</p>${a.acao && a.acao2 ? `<div class="ac"><button class="bt">${a.acao}</button><a href="#">${a.acao2}</a></div>` : ''}</div></li>`

export const contrib = () => { const l = d.itens.filter((i) => i.varDia).sort((a, b) => b.varDia - a.varDia), m = Math.max(...l.map((i) => Math.abs(i.varDia))); return `<div class="ctr">${l.map((i) => `<div><span>${i.cod}</span><i class="bz"><u class="${cls(i.varDia)}" style="width:${(Math.abs(i.varDia) / m) * 50}%"></u></i><b class="${cls(i.varDia)}">${nS(i.varDia)}</b><small>${pS(i.dia, 2)}</small></div>`).join('')}</div>` }

const cair = () => `<h2 class="h2b">Vai cair na conta</h2><table class="cai"><tbody>${[['14 jan', 'KNCR11', 'rendimento', 'R$\u00a063,00'], ['22 jan', 'LCI Banco Litoral', 'vencimento', 'cerca de R$\u00a08.690'], ['29 jan', 'ITUB4', 'juros, já sem imposto', 'R$\u00a029,29']].map(([a, b, c, v]) => `<tr><td>${a}</td><td><b>${b}</b> ${c}</td><td>${v}</td></tr>`).join('')}</tbody></table>`
const conta = () => `<section class="conta"><h2>2026 em uma conta</h2><div class="eq"><div><b>${rs(d.inicio, 0)}</b><span>em 31 de dezembro de 2025</span></div><em>+</em><div><b>${rs(d.ano.colocou, 0)}</b><span>que você colocou</span></div><em>+</em><div><b class="up">${rs(d.ano.rendeu, 0)}</b><span>que o dinheiro rendeu</span></div><em>=</em><div><b>${rs(d.total, 0)}</b><span>hoje</span></div></div><p>Se os mesmos depósitos tivessem ido para um investimento que paga 100% do CDI, teriam rendido cerca de ${rs(d.ano.cdi, 0)}: ${rs(d.ano.cdi - d.ano.rendeu, 0)} a mais, antes do imposto.</p></section>`

const tabelaMeses = () => `<div class="tm"><div class="l r0"><span></span>${d.meses.map((m, i) => `<span${i === 11 ? ' class="hj"' : ''}>${m.mes}</span>`).join('')}<span>jan</span><span>fev</span><span>mar</span><span></span></div>
<div class="l"><span>Valor, em mil</span>${d.meses.map((m) => `<span>${mil(m.valor)}</span>`).join('')}<p class="nota">Em 8 de cada 10 casos, o valor termina dentro da área amarela: de ${mil(d.proj[0].min)} a ${mil(d.proj[0].max)} mil em 30/01 e de ${mil(d.proj[1].min)} a ${mil(d.proj[1].max)} mil em 30/03. É estimativa, não promessa. Cobre ${d.cobertura}% da carteira.</p></div>
<div class="l"><span>Você colocou</span>${d.meses.map((m) => `<span>${m.colocou ? num(m.colocou, 0) : '0'}</span>`).join('')}</div>
<div class="l f"><span>Rendeu</span>${d.meses.map((m) => `<span class="${cls(m.rendeu)}">${nS(m.rendeu, 0)}</span>`).join('')}</div></div>`

const painelSino = () => { const g = [['Precisam de você', d.avisos.filter((a) => a.pede)], ['Mexem com a sua carteira', d.avisos.filter((a) => !a.pede && a.tipo !== 'Provento')], ['Dinheiro a receber', d.avisos.filter((a) => a.tipo === 'Provento')]]
  return `<div class="pop" role="dialog" aria-label="Avisos"><header><h2>Avisos</h2><a href="#">Marcar como lidos</a></header>${g.map(([t, l]) => `<h4>${t}</h4><ul>${l.map((a) => `<li${a.novo ? ' class="nv"' : ''}>${ic(a.icone, 20, a.novo ? 'fill' : 'regular')}<div><h3>${a.titulo}</h3><p>${a.texto}</p>${a.acao ? `<div class="ac"><a href="#">${a.acao}</a>${a.acao2 ? `<a href="#">${a.acao2}</a>` : ''}</div>` : ''}</div><time>${a.data}</time></li>`).join('')}</ul>`).join('')}<footer><a href="#">Escolher o que me avisa</a></footer></div>` }

const inicio = (tema, sino) => pagina({ dir: 'a', titulo: 'Início', tema, corpo: `<div class="app">${lateral(0)}<main>
<div class="ceu">${topo(sino)}${valor('ITUB4 puxou para cima; PETR4 e WEGE3 seguraram.')}<p class="q">${quando}</p>
<div class="graf">${horizonte({ H: 250, L: 104, col: 62, R: 114, n: 12 })}${tabelaMeses()}</div></div>
${faixaClasses()}<div class="chao">${legenda()}
<div class="duas"><section><h2>Para ver agora</h2><ul class="av">${[0, 1, 2, 3, 6].map((i) => aviso(d.avisos[i])).join('')}</ul><a class="ml" href="a-inicio-sino.html">Ver os ${d.avisos.length} avisos</a></section>
<section><h2>O que mexeu no valor hoje</h2>${contrib()}<p class="obs">Em reais, até 14:05. Renda fixa e fundos entram amanhã, quando o valor de hoje sair.</p>${cair()}</section></div></div>${conta()}</main></div>${sino ? painelSino() : ''}` })

const abas = `<nav class="abas"><a class="on" aria-current="page">O que tenho</a><a>Desempenho</a><a>Proventos</a><a>Risco</a><a>Vendas e imposto</a></nav>`
const cab = (c, cols) => `<section class="grp" id="${c.id}"><table><colgroup>${[238, 140, 196, 194, 150, 150, 92].map((w) => `<col style="width:${w}px">`).join('')}</colgroup><thead><tr class="tt"><th colspan="4"><h2><i class="q k-${c.id}"></i>${c.nome}</h2></th><th>${rs(c.valor)}</th><th class="${cls(c.res)}">${rsS(c.res)}</th><th>${pct(c.peso)}</th></tr><tr>${cols.map((x) => `<th>${x}</th>`).join('')}</tr></thead><tbody>`
const res = (i) => i.res === null ? '<td class="mut">Sem taxa</td>' : `<td class="${cls(i.res)}">${nS(i.res)}<small>${pS(i.resPct)}</small></td>`
const nome = (i) => `<td><b>${i.cod}</b><small>${i.nome}</small></td>`
const grupos = () => d.classes.map((c) => {
  if (c.id === 'rf') return cab(c, ['Papel', 'Rende', 'Vence <i class="sl"></i> hoje', 'Você aplicou', 'Vale em 29/12', 'Resultado', 'Peso']) + c.itens.map((i) => `<tr>${nome(i)}<td>${i.taxa ?? '<a href="#">Informar a taxa</a>'}</td><td><span class="prazo"><u style="left:${i.passou * 100}%"></u></span>${i.vence}<small>${i.falta}</small></td><td>${num(i.aplicado)}</td><td><b>${num(i.valor)}</b>${i.basis === 'custo' ? '<small>valor aplicado</small>' : ''}</td>${res(i)}<td>${pct(i.peso)}</td></tr>`).join('') + '</tbody></table></section>'
  if (c.id === 'fundos') return cab(c, ['Fundo', 'Cotas', 'Valor da cota', 'Você aplicou', 'Vale hoje', 'Resultado', 'Peso']) + c.itens.map((i) => `<tr>${nome(i)}<td>${num(i.cotas, 3)}<small>resgate ${i.resgate}</small></td><td>${num(i.cota, 6)}<small>em ${i.dataCota}</small></td><td>${num(i.aplicado)}</td><td><b>${num(i.valor)}</b><small>${i.ir ? 'IR estimado ' + num(i.ir) : 'sem IR a pagar'}</small></td>${res(i)}<td>${pct(i.peso)}</td></tr>`).join('') + '</tbody></table></section>'
  return cab(c, [c.id === 'acoes' ? 'Ação' : c.nome.slice(0, -1), 'Quantidade', 'Preço agora', 'Você pagou, em média', 'Vale hoje', 'Resultado', 'Peso']) + c.itens.map((i) => `<tr>${nome(i)}<td>${i.qtd}</td><td>${num(i.preco)}<small class="${cls(i.dia)}">${pS(i.dia, 2)} hoje</small></td><td>${num(i.medio)}</td><td><b>${num(i.valor)}</b></td>${res(i)}<td>${pct(i.peso)}</td></tr>`).join('') + '</tbody></table></section>'
}).join('')
const carteira = (tema) => pagina({ dir: 'a', titulo: 'Carteira', tema, corpo: `<div class="app">${lateral(1)}<main>
<div class="ceu cz">${topo()}<div class="lz"><div>${valor(`<b>${rsS(d.resTotal)}</b> desde que você comprou (${pS((d.resTotal / d.aplicadoTotal) * 100)}).`)}<p class="q">${quando}</p></div><div class="btns"><button class="bt sec">Atualizar pela B3</button><button class="bt">${ic('plus', 17, 'bold')}Adicionar</button></div></div>${abas}</div>
${faixaClasses()}<div class="chao">${legenda()}${grupos()}<p class="obs">Resultado: valor de hoje menos o que você aplicou, em reais, sem contar proventos nem imposto. A LIG entra pelo valor aplicado até você informar a taxa.</p></div></main></div>` })

const cel = (tema) => pagina({ dir: 'a', titulo: 'Início no celular', tema, classe: 'cel', corpo: `<main><div class="ceu"><div class="topo"><span class="sb">${marca('simbolo-escuro.svg')}</span><button class="cart">Longo prazo ${ic('caret-down', 15, 'bold')}</button><button class="ib" aria-label="Buscar">${ic('magnifying-glass', 22)}</button><button class="sino" aria-label="${d.novos} avisos novos">${ic('bell', 22)}<b>${d.novos}</b></button></div>${valor('ITUB4 puxou para cima.')}<p class="q">Bolsa às 14:05. Renda fixa e fundos de 29/12.</p>
${horizonte({ H: 190, L: 50, col: 31, R: 38, n: 6, compacto: true })}
<div class="tc">${['', ...d.meses.slice(-6).map((m) => m.mes), 'jan', 'fev', 'mar', ''].map((t) => `<span${t === 'dez' ? ' class="hj"' : ''}>${t}</span>`).join('')}</div>
<p class="nota">Daqui a 3 meses, provavelmente entre <b>${rs(d.proj[1].min / 1000, 1)} mil</b> e <b>${rs(d.proj[1].max / 1000, 1)} mil</b>. Vale para 8 de cada 10 casos e cobre ${d.cobertura}% da carteira. É estimativa, não promessa.</p></div>
${faixaClasses()}<div class="chao">
<section><h2>Para ver agora</h2><ul class="av">${[0, 1, 2].map((i) => aviso(d.avisos[i])).join('')}</ul><a class="ml" href="#">Ver os ${d.avisos.length} avisos</a></section>
<section><h2>Onde está o dinheiro</h2>${legenda()}</section>
<section><h2>Mês a mês</h2><table class="mm"><thead><tr><th>2026</th><th>Você colocou</th><th>Rendeu</th><th>Valor</th></tr></thead><tbody>${d.meses.slice(-6).reverse().map((m, i) => `<tr><td>${i ? m.mes : 'dez, até hoje'}</td><td>${num(m.colocou, 0)}</td><td class="${cls(m.rendeu)}">${nS(m.rendeu, 0)}</td><td><b>${num(m.valor, 0)}</b></td></tr>`).join('')}</tbody></table><a class="ml" href="#">Ver o ano todo</a></section>
<section><h2>O que mexeu no valor hoje</h2>${contrib()}${cair()}</section></div></main><nav class="bx">${[nav[0], nav[1], nav[2], nav[3], ['user', 'Perfil']].map(([i, t], k) => `<a${k ? '' : ' class="on" aria-current="page"'}>${ic(i, 23, k ? 'regular' : 'fill')}${t}</a>`).join('')}</nav>` })

export default { 'a-inicio': inicio('claro'), 'a-inicio-escuro': inicio('escuro'), 'a-inicio-sino': inicio('claro', true), 'a-carteira': carteira('claro'), 'a-inicio-celular': cel('claro') }
