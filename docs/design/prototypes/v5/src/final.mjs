// Visual final da v5: a base é a direção C; a lista vem da B; o sino, "O que mexeu", "Vai cair na conta" e a conta do ano vêm da A.
import { grande, pequena, semPreco, parcial } from './dados-final.mjs'
import * as u from './util.mjs'
import telas from './final-telas.mjs'

const { ic, pct, pS, mil, cls, marca, pagina } = u
/** Valores ocultos: estas quatro só imprimem dinheiro e quantidade da pessoa. Preço de mercado usa u.num. */
let OC = false
const rs = (...a) => OC ? 'R$\u00a0••••' : u.rs(...a), rsS = (...a) => OC ? 'R$\u00a0••••' : u.rsS(...a), num = (...a) => OC ? '••••' : u.num(...a), nS = (...a) => OC ? '••••' : u.nS(...a)
const oculto = (f) => { OC = true; const h = f().replace(/R\$\u00a0[\d.]+(,\d+)?( mil)?/g, 'R$\u00a0••••').replace('Compra de 20 WEGE3 por até R$\u00a0••••, preparada', 'Compra de WEGE3, preparada'); OC = false; return h }

const nb = (t) => t.replace(/R\$ /g, 'R$\u00a0')
const bloco = (a) => `<span class="ci k-${a.classe}">${a.dia ? `<b>${a.dia}</b>${a.mes}` : a.cod}</span>`
const nav = [['house', 'Início', 'inicio'], ['wallet', 'Carteira', 'carteira'], ['compass', 'Descobrir'], ['receipt', 'Ordens'], ['scales', 'Mudanças']]
const trilho = (at) => `<aside class="tr"><div class="logo">${marca('simbolo-mono.svg')}</div><nav>${nav.map(([i, t, h], k) => `<a href="${h ? h + '.html' : '#'}"${k === at ? ' class="on" aria-current="page"' : ''}>${ic(i, 26, k === at ? 'fill' : 'bold')}${t}</a>`).join('')}</nav><div class="pe"><a href="#">${ic('user', 26, 'bold')}Marina</a></div></aside>`
const barra = (at) => `<nav class="bx">${[nav[0], nav[1], nav[2], nav[3], ['user', 'Perfil']].map(([i, t, h], k) => `<a href="${h ? h + '-celular.html' : '#'}"${k === at ? ' class="on" aria-current="page"' : ''}>${ic(i, 24, k === at ? 'fill' : 'bold')}${t}</a>`).join('')}</nav>`
const topo = (d, btn = '', sino) => `<header class="topo"><button class="cart">Longo prazo ${ic('caret-down', 18, 'bold')}</button>${btn}<button class="rd" aria-label="Buscar">${ic('magnifying-glass', 22, 'bold')}</button><a class="rd${sino ? ' ab' : ''}" href="${sino ? 'inicio' : 'inicio-sino'}.html" aria-label="Avisos, ${d.novos} novos">${ic('bell', 22, sino ? 'fill' : 'bold')}<b>${d.novos}</b></a></header>`
const valor = (d, frase, curto) => `<div class="val"><h1>${rs(d.total)}</h1><button aria-label="${OC ? 'Mostrar' : 'Ocultar'} valores">${ic(OC ? 'eye-slash' : 'eye', 22, 'bold')}</button></div><p class="fr">${frase}</p><p class="q">${curto ? d.precoCurto : d.preco}</p>${d.faixaAviso ? `<p class="at" role="status">${ic('warning-circle', 20, 'bold')}<span>${nb(d.faixaAviso)}</span></p>` : ''}`
const frHoje = (d, curto) => `<b class="${cls(d.hoje)}">${rsS(d.hoje)} ${d.frase}</b>${curto ? (d.frase === 'hoje' ? `. ${d.porqueCurto}` : ` (${pS(d.hojePct, 2)}).`) : ` (${pS(d.hojePct, 2)}). ${d.porque}`}`

const agora = (d, n = 9) => `<section class="ag"><h2>Para ver agora</h2><ul class="av">${d.agora.slice(0, n).map((a, i) => `<li>${bloco(a)}<div><h3>${a.titulo}</h3><p>${nb(a.texto)}</p>${a.acao ? `<div class="ac"><button class="bt${i ? ' s' : ''}">${a.acao}</button>${a.acao2 ? `<button class="bt s">${a.acao2}</button>` : ''}</div>` : ''}</div></li>`).join('')}</ul></section>`

const barras = (d, n, H, nota = true) => {
  const l = d.meses.slice(-n).map((m, i, a) => OC && m.valor ? { ...m, rendeu: (m.rendeu / (m.valor - m.rendeu)) * 100 } : m), v = l.map((m) => m.rendeu ?? 0), mx = Math.max(...v), mn = Math.min(0, ...v), g = 100 / n
  const util = H - 22 - (mn < 0 ? 24 : 0), k = util / (mx - mn), z = 22 + mx * k, vazios = l.filter((m) => m.valor === undefined).length
  return `<section class="rd-m"><h2>Quanto rendeu em cada mês</h2><div class="mes"><div class="bars" style="height:${H}px"><i class="zero" style="top:${z}px"></i>${vazios ? `<em style="left:4px;width:${Math.max(vazios * g, 17)}%;bottom:${H - z + 10}px">${d.comecou}</em>` : ''}${l.map((m, i) => { if (m.valor === undefined) return ''; const p = m.rendeu >= 0, h = Math.max(Math.abs(m.rendeu) * k, 3); return `<b class="${p ? 'p' : 'n'}" style="left:calc(${i * g}% + 3px);width:calc(${g}% - 6px);height:${h}px;top:${p ? z - h : z + 2}px"></b><span style="left:${i * g}%;width:${g}%;top:${p ? z - h - 21 : z + h + 4}px">${OC ? pS(m.rendeu) : nS(m.rendeu, 0)}</span>` }).join('')}</div>
  <div class="ln" style="grid-template-columns:repeat(${n},1fr)">${l.map((m, i) => `<span class="${i === n - 1 ? 'hj' : m.valor === undefined ? 'vz' : ''}"><b>${m.mes}</b>${m.valor === undefined ? '&nbsp;' : OC ? '' : mil(m.valor)}</span>`).join('')}</div></div>${nota ? `<p class="ob">Com os proventos recebidos. ${OC ? 'Em porcentagem, porque os valores estão ocultos.' : 'Embaixo de cada mês, o valor da carteira em mil reais.'} Dezembro vai até hoje.</p>` : ''}</section>` }

const milR = (v) => OC ? rs(v) : Math.abs(v) >= 20000 ? `${rs(v / 1000, 1)} mil` : rs(v, 0)
/** Passado e faixa provável na mesma linha do tempo. O que não tem projeção entra parado no valor de hoje. */
const futuro = (d, { W, H, n, cel } = {}) => {
  const past = d.meses.filter((m) => m.valor !== undefined).slice(-n), f = d.faixas, h = past.length - 1, L = cel ? 42 : 62, R = cel ? 8 : f.length ? 150 : 24, B = 26
  const vs = [...past.flatMap((m) => [m.valor, m.posto]), ...f.flatMap((x) => [d.total + x.cai, d.total + x.sobe])], a = Math.min(...vs), b = Math.max(...vs), g0 = (b - a) / 3
  const p10 = 10 ** Math.floor(Math.log10(g0)), pas = [1, 2, 5, 10].map((k) => k * p10).find((k) => k >= g0 * 0.8), y0v = Math.max(0, Math.floor(a / pas) * pas), y1v = b + (b - a) * 0.06
  const cols = h + (f.length ? 3 : 0) + 0.5, col = (W - L - R - 14) / cols, x = (i) => L + 14 + i * col, y = (v) => 14 + (H - B - 24) * (1 - (v - y0v) / (y1v - y0v)), x0 = x(h), yh = y(d.total)
  const ln = (k) => past.map((m, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(m[k]).toFixed(1)}`).join('')
  const gr = []; for (let v = y0v; v <= y1v; v += pas) gr.push(v)
  const pt = (k) => [y(d.total + f[0][k]), y(d.total + f[1][k])]
  const curva = (k) => { const [p, q] = pt(k), i = (q - p) / 2; return `C${x0 + col * 0.35},${yh + (p - yh) * 0.6} ${x(h + 1) - col * 0.35},${p - i * 0.35} ${x(h + 1)},${p}S${x(h + 3) - col * 0.8},${q - i * 0.7} ${x(h + 3)},${q}` }
  const volta = (k) => { const [p, q] = pt(k), i = (q - p) / 2; return `L${x(h + 3)},${q}C${x(h + 3) - col * 0.8},${q - i * 0.7} ${x(h + 1) + col * 0.35},${p + i * 0.35} ${x(h + 1)},${p}S${x0 + col * 0.35},${yh + (p - yh) * 0.6} ${x0},${yh}` }
  let ys = f.length ? [y(d.total + f[1].sobe), y(d.total + f[1].meio), y(d.total + f[1].cai)] : []
  if (ys.length) { ys[1] = Math.max(ys[1], 60); ys[0] = Math.max(16, Math.min(ys[0], ys[1] - 44)); ys[2] = Math.max(ys[2], ys[1] + 44); const ex = ys[2] + 16 - H; if (ex > 0) ys = ys.map((v) => v - ex) }
  const c = (k) => (d.faixas[1][k] / d.total) * 100, passo = cel && past.length > 5 ? 2 : 1
  const id = `luz${W}${n}`
  const svg = `<svg class="hz" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${f.length ? `Valor da carteira de ${past[0].mes} até hoje, ${rs(d.total, 0)}, e faixa provável em 3 meses: de ${rs(d.total + f[1].cai, 0)} a ${rs(d.total + f[1].sobe, 0)}` : `Valor da carteira de ${past[0].mes} até hoje, ${rs(d.total, 0)}`}">
  <defs><linearGradient id="${id}" x1="0" x2="1"><stop offset="0" style="stop-color:var(--ic-range-from)"/><stop offset="1" style="stop-color:var(--ic-range-to)"/></linearGradient></defs>
  ${gr.map((v) => `<line class="g" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text class="ax" x="${L - 10}" y="${y(v) + 5}" text-anchor="end">${OC ? '' : v ? `${num(v / 1000, 0)}${cel ? '' : ' mil'}` : '0'}</text>`).join('')}
  <path class="ar" d="${ln('valor')}${[...past].reverse().map((m, i) => `L${x(h - i).toFixed(1)},${y(m.posto).toFixed(1)}`).join('')}Z"/><path class="l2" d="${ln('posto')}"/>
  ${f.length ? `<path fill="url(#${id})" d="M${x0},${yh}${curva('sobe')}${volta('cai')}Z"/><path class="bo" d="M${x0},${yh}${curva('sobe')}"/><path class="bo" d="M${x0},${yh}${curva('cai')}"/><path class="me" d="M${x0},${yh}${curva('meio')}"/>` : ''}
  <path class="l1" d="${ln('valor')}"/><line class="lh" x1="${x0}" x2="${x0}" y1="6" y2="${H - B}"/>
  ${past.slice(0, -1).map((m, i) => `<circle class="pt" cx="${x(i)}" cy="${y(m.valor)}" r="4"/>`).join('')}<circle class="ha" cx="${x0}" cy="${yh}" r="${cel ? 16 : 20}"/><circle class="so" cx="${x0}" cy="${yh}" r="${cel ? 9 : 11}"/>
  ${past.map((m, i) => (i % passo === h % passo ? `<text class="ax${i === h ? ' hj' : ''}" x="${x(i)}" y="${H - 6}" text-anchor="middle">${i === h ? 'hoje' : m.mes}</text>` : '')).join('')}${f.length ? `${cel ? '' : `<text class="ax" x="${x(h + 1)}" y="${H - 6}" text-anchor="middle">${f[0].ate}</text>`}<text class="ax" x="${x(h + 3) - (cel ? 8 : 0)}" y="${H - 6}" text-anchor="middle">${f[1].ate}</text>` : ''}
  ${f.length && !cel ? [['Se subir', 'sobe'], ['No meio', 'meio'], ['Se cair', 'cai']].map(([t, k], i) => `<text class="fl" x="${x(h + 3) + 16}" y="${ys[i] - 3}">${OC ? t : `${t}, ${pS(c(k))}`}</text><text class="fx" x="${x(h + 3) + 16}" y="${ys[i] + 16}">${OC ? pS(c(k)) : milR(d.total + d.faixas[1][k])}</text>`).join('') : ''}</svg>`
  const tres = f.length && cel ? `<dl class="tres">${[['Se cair', 'cai'], ['No meio', 'meio'], ['Se subir', 'sobe']].map(([t, k]) => `<div><dt>${t}</dt><dd>${OC ? pS(c(k)) : `${milR(d.total + d.faixas[1][k])}<small>${pS(c(k))}</small>`}</dd></div>`).join('')}</dl>` : ''
  const fundos = d.itens.some((i) => i.classe === 'fundos')
  const tx = f.length ? `A área amarela é uma estimativa, não promessa: em 8 de cada 10 vezes, o valor fica dentro dela. Em 1 mês, até ${f[0].ate}, de ${OC ? pS((f[0].cai / d.total) * 100) : milR(d.total + f[0].cai)} a ${OC ? pS((f[0].sobe / d.total) * 100) : milR(d.total + f[0].sobe)}. Cobre ${d.coberto}% da carteira${fundos ? '; os fundos não têm projeção e entram com o valor de hoje' : ''}. Não conta depósitos novos.` : 'Ainda não dá para estimar os próximos meses: nenhum papel da carteira tem histórico suficiente. A faixa aparece aqui quando tiver.'
  return `<section class="fu"><h2>${f.length ? 'Para onde pode ir em 3 meses' : 'Como sua carteira chegou até aqui'}</h2><p class="lg"><span><i class="k1"></i>O que você tem</span><span><i class="k2"></i>O que você colocou</span>${f.length ? '<span><i class="k3"></i>Faixa provável</span>' : ''}</p>${svg}${tres}<p class="ob">${tx}</p></section>` }

const mexeu = (d, n = 8) => { const l = d.itens.filter((i) => i.varDia); if (l.length < 2) return ''
  const s = [...l].sort((a, b) => Math.abs(b.varDia) - Math.abs(a.varDia)).slice(0, n).sort((a, b) => b.varDia - a.varDia), m = Math.max(...s.map((i) => Math.abs(i.varDia)))
  return `<section class="mx"><h2>${d.mexeu}</h2><div class="ctr">${s.map((i) => `<div><span class="tk k-${i.classe}">${i.cod}</span><i class="bz"><u class="${cls(i.varDia)}" style="width:${(Math.abs(i.varDia) / m) * 50}%"></u></i><b class="${cls(i.varDia)}">${nS(i.varDia)}</b><small>${pS(i.dia, 2)}</small></div>`).join('')}</div><p class="ob">${d.nota}</p></section>` }

const cair = (d) => `<section class="cr"><h2>Vai cair na conta</h2><ul>${d.cair.map(([dia, mes, c, n, t, v]) => `<li><span class="ci k-${c}"><b>${dia}</b>${mes}</span><div><b>${n}</b><small>${t}</small></div><strong>${nb(v)}</strong></li>`).join('')}</ul></section>`

const conta = (d) => { const a = d.ano, t = [], p = (op, v, tx, k = '') => t.push(`${op ? `<em>${op}</em>` : ''}<div class="${k}"><b>${rs(v, 0)}</b><span>${tx}</span></div>`)
  if (a.inicio > 0) p('', a.inicio, 'em 31/12/2025')
  p(a.inicio > 0 ? '+' : '', a.colocou, 'que você colocou'); p('+', a.rendeu, 'que o dinheiro rendeu', 'up')
  if (a.proventos > 0) p('−', a.proventos, 'de proventos, já na sua conta')
  p('=', d.total, 'na carteira hoje', 'hj')
  return `<section class="cta"><h2>2026 em uma conta</h2><div class="eq">${t.join('')}</div><p>${OC ? 'Os valores estão ocultos. Toque no olho, ao lado do total, para mostrar.' : `Os mesmos depósitos, a 100% do CDI, teriam rendido cerca de ${rs(d.cdi, 0)}: ${rs(d.cdi - a.rendeu, 0)} a mais, antes do imposto.`}</p></section>` }

const painel = (d) => `<div class="pop" role="dialog" aria-label="Avisos"><header><h2>Avisos</h2><button>Marcar todos como lidos</button></header>
<h4>Para ver agora</h4><ul class="cu">${d.agora.map((a) => `<li class="nv">${bloco(a)}<h3>${a.titulo}</h3>${ic('caret-right', 18, 'bold')}</li>`).join('')}</ul>
<h4>Novidades da sua carteira</h4><ul>${d.avisos.map((a) => `<li${a.novo ? ' class="nv"' : ''}>${bloco(a)}<div><h3>${a.titulo}</h3><p>${nb(a.texto)}</p></div><time>${a.data}</time></li>`).join('')}</ul>${d.jornais?.length ? `<h4>Nos jornais</h4><ul>${d.jornais.map((a) => `<li>${bloco(a)}<div><h3>${a.titulo}</h3><p>${a.jornal}</p></div><time>${a.data}</time></li>`).join('')}</ul>` : ''}</div>`

const inicio = (d, { tema = 'claro', sino, classe = '' } = {}) => { const mx = mexeu(d, 6)
  return pagina({ dir: 'final', titulo: 'Início', tema, classe, corpo: `<div class="app">${trilho(0)}<main>${topo(d, '', sino)}
<div class="g1"><div>${valor(d, frHoje(d))}${barras(d, 12, mx ? 196 : 290)}</div><div>${agora(d)}${mx ? '' : cair(d)}</div></div>
${conta(d)}<div class="g3${mx ? '' : ' so1'}">${futuro(d, mx ? { W: 830, H: 380, n: 12 } : { W: 1256, H: 320, n: 12 })}${mx ? `<div>${cair(d)}${mx}</div>` : ''}</div></main></div>${sino ? painel(d) : ''}` }) }

const abas = `<nav class="abas" aria-label="Partes da carteira"><a href="carteira.html" class="on" aria-current="page">O que tenho</a><a href="carteira-desempenho.html">Desempenho</a><a href="carteira-proventos.html">Proventos</a><a href="carteira-risco.html">Risco</a><a href="carteira-imposto.html">Vendas e imposto</a></nav>`
const sub = (i) => i.classe === 'rf' ? `${i.nome}, vence ${i.vence}` : i.classe === 'fundos' ? `${num(i.cotas, 3)} cotas × ${u.num(i.cota, 4)} em ${i.dataCota}` : `${i.nome}, ${OC ? '••••' : i.qtd}${i.preco ? ` × ${u.num(i.preco)}` : ' unidades'}`
const bl = (c, tag = 'button') => c.falhou ? `<div class="blc k-nada"><h2>${c.nome}</h2><div><span>Não carregou</span></div></div>` : `<${tag} class="blc k-${c.id}"${tag === 'button' ? ` aria-pressed="false" data-c="${c.id}"` : ''}><h2>${c.nome}<i>${pct(c.peso)}</i></h2><div><b>${rs(c.valor)}</b><span>${rsS(c.res)}<u> de resultado</u></span></div></${tag}>`
const linha = (i, sel, det) => `<li${sel ? ' class="sel" aria-current="true"' : ''}><a href="${sel ? 'carteira' : 'carteira-detalhe'}.html"><span class="n"><b>${i.cod}</b><small>${det && i.classe === 'fundos' ? `${num(i.cotas, 3)} cotas` : sub(i)}</small></span><span>${num(i.aplicado)}</span><span>${i.valor === null ? '<b class="sp">Sem preço</b><small>fora do total</small>' : `<b>${num(i.valor)}</b>${i.basis === 'custo' && !det ? '<small>valor aplicado</small>' : ''}`}</span>${i.valor === null ? '<span></span>' : i.res === null ? `<span class="tx">${det ? 'Sem taxa' : 'Informar taxa'}</span>` : `<span class="${cls(i.res)}">${nS(i.res)}${det ? '' : `<small>${pS(i.resPct)}</small>`}</span>`}<span class="${i.dia === undefined ? '' : cls(i.dia)}">${i.dia === undefined ? '' : pS(i.dia, 2)}</span><span>${i.valor === null ? '' : pct(i.peso)}</span></a></li>`
const ficha = (d, cel) => { const i = d.itens.find((x) => x.cod === d.detalhe.cod && x.nome === d.detalhe.emissor)
  return `<aside class="fi"><header class="k-${i.classe}"><div><h2>LCI Banco Litoral</h2><a href="carteira${cel ? '-celular' : ''}.html" aria-label="Fechar">${ic('x', 20, 'bold')}</a></div><b>${rs(i.valor)}</b><span>valor de 29/12</span></header>
<div class="ven"><span class="ci k-${i.classe}"><b>22</b>jan</span><p><b>Vence em 23 dias.</b> Cerca de R$\u00a08.690 voltam para a sua conta, sem imposto de renda.</p></div>
<div class="pz"><i><u style="width:${i.passou * 100}%"></u></i><span>22/01/2026<br>você aplicou</span><span>22/01/2027<br>vence</span></div>
<dl><dt>Você aplicou</dt><dd>${rs(i.aplicado)}</dd><dt>Resultado</dt><dd class="up">${rsS(i.res)} (${pS(i.resPct)})</dd><dt>Rende</dt><dd>${i.taxa}<small>calculada pelo app</small></dd><dt>Peso na carteira</dt><dd>${pct(i.peso)}</dd><dt>De onde veio</dt><dd>Planilha da B3, 30/12</dd></dl>
<div class="ac"><button class="bt s">Corrigir a taxa</button></div></aside>` }
const filtro = `<script>document.querySelectorAll('.blc[data-c]').forEach(b=>b.onclick=()=>{const on=b.getAttribute('aria-pressed')!=='true';document.querySelectorAll('.blc[data-c]').forEach(x=>x.setAttribute('aria-pressed',x===b&&on));document.querySelectorAll('.gr').forEach(g=>g.classList.toggle('fora',on&&!g.contains(b)))})</script>`
const notaT = (d) => `Resultado: valor de hoje menos o que você aplicou, sem contar proventos nem imposto. Em “${d.coluna}”, só o que tem preço de bolsa.${d.itens.some((i) => i.basis === 'custo') ? ' Papel sem taxa conta pelo valor aplicado.' : ''} Toque em um bloco para ver só aquele tipo.`
const carteira = (d, { tema = 'claro', det, classe = '' } = {}) => pagina({ dir: 'final', titulo: 'Carteira', tema, classe, corpo: `<div class="app">${trilho(1)}<main>${topo(d, `<a class="bt s" href="importar.html">Enviar arquivos</a><button class="bt">${ic('plus', 18, 'bold')}Adicionar</button>`)}
${valor(d, `<b class="${cls(d.res)}">${rsS(d.res)}</b> desde que você comprou (${pS((d.res / d.aplicado) * 100)}).`)}${abas}
<div class="ct${det ? ' det' : ''}"><div class="tb"><div class="hd"><span></span><div><span>Papel</span><span>Você aplicou</span><span>Vale hoje</span><span>Resultado</span><span>${d.coluna}</span><span>Peso</span></div></div>
${d.classes.map((c) => `<section class="gr" id="${c.id}">${bl(c)}<ul>${c.falhou ? `<li class="fa"><p>Não conseguimos carregar seus fundos. Seus dados estão salvos.</p><button class="bt s">${ic('arrows-clockwise', 18, 'bold')}Tentar de novo</button></li>` : c.itens.map((i) => linha(i, det && i.cod === d.detalhe.cod, det)).join('')}</ul></section>`).join('')}
<div class="tt"><span></span><div><span>Total</span><span>${num(d.aplicado)}</span><span>${num(d.total)}</span><span class="${cls(d.res)}">${nS(d.res)}</span><span class="${cls(d.hoje)}">${pS(d.hojePct, 2)}</span><span>100%</span></div></div><p class="ob">${notaT(d)}</p></div>${det ? ficha(d) : ''}</div></main></div>${filtro}` })

const inicioCel = (d) => pagina({ dir: 'final', titulo: 'Início no celular', classe: 'cel', corpo: `<main>${topo(d)}${valor(d, frHoje(d, true), true)}${agora(d, 2)}${barras(d, 6, 176)}${conta(d)}${futuro(d, { W: 358, H: 220, n: 6, cel: true })}${cair(d)}${mexeu(d, 5)}</main>${barra(0)}` })
const carteiraCel = (d) => pagina({ dir: 'final', titulo: 'Carteira no celular', classe: 'cel', corpo: `<main>${topo(d, `<button class="rd ad" aria-label="Adicionar">${ic('plus', 22, 'bold')}</button>`)}${valor(d, `<b class="${cls(d.res)}">${rsS(d.res)}</b> desde que você comprou.`, true)}${abas}
${d.classes.map((c) => `<section class="gr" id="${c.id}">${bl(c, 'header')}<ul>${c.falhou ? `<li class="fa"><p>Não conseguimos carregar seus fundos. Seus dados estão salvos.</p><button class="bt s">${ic('arrows-clockwise', 18, 'bold')}Tentar de novo</button></li>` : c.itens.map((i) => `<li><a href="#"><span class="n"><b>${i.cod}</b><small>${sub(i)}</small></span><span>${i.valor === null ? '<b class="sp">Sem preço ainda</b>' : `<b>${num(i.valor)}</b>`}${i.valor === null ? '<small>fora do total</small>' : i.res === null ? '<small class="tx">Informar taxa</small>' : `<small class="${cls(i.res)}">${nS(i.res)}</small>`}</span></a></li>`).join('')}</ul></section>`).join('')}<p class="ob">Embaixo de cada valor, o resultado em reais desde a compra, sem contar proventos nem imposto.</p></main>${barra(1)}` })

export const H = { trilho, barra, topo, abas, valor, u, bloco, nb, pagina, ic, pct, pS, mil, cls, marca, rs, rsS, num, nS, conta, cair, barras }
const pagCel = (titulo, corpo, at) => pagina({ dir: 'final', titulo, classe: 'cel', corpo: `<main>${corpo}</main>${at === undefined ? '' : barra(at)}` })

export default {
  'inicio': inicio(grande), 'inicio-sino': inicio(grande, { sino: true }), 'inicio-escuro': inicio(grande, { tema: 'escuro' }),
  'inicio-pequena': inicio(pequena), 'inicio-sem-projecao': inicio({ ...pequena, faixas: [] }), 'inicio-celular': inicioCel(grande),
  'inicio-sem-preco': inicio(semPreco), 'inicio-sem-preco-celular': inicioCel(semPreco),
  'inicio-oculto': oculto(() => inicio(grande)), 'inicio-oculto-celular': oculto(() => inicioCel(grande)),
  'carteira': carteira(grande), 'carteira-detalhe': carteira(grande, { det: true }), 'carteira-escuro': carteira(grande, { tema: 'escuro' }),
  'carteira-pequena': carteira(pequena), 'carteira-celular': carteiraCel(grande),
  'carteira-detalhe-celular': pagCel('Detalhe no celular', ficha(grande, true)),
  'carteira-sem-preco': carteira(semPreco), 'carteira-sem-preco-celular': carteiraCel(semPreco),
  'carteira-oculto': oculto(() => carteira(grande)), 'carteira-oculto-celular': oculto(() => carteiraCel(grande)),
  'carteira-erro': carteira(parcial), 'carteira-erro-celular': carteiraCel(parcial),
  ...telas(H, grande),
}
