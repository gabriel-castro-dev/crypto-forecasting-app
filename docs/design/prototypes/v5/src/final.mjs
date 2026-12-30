// Visual final da v5: a base é a direção C; a lista vem da B; o sino, "O que mexeu", "Vai cair na conta" e a conta do ano vêm da A.
import { grande, grandeFechado, pequena } from './dados-final.mjs'
import { ic, rs, rsS, num, nS, pct, pS, mil, cls, marca, pagina } from './util.mjs'

const nb = (t) => t.replace(/R\$ /g, 'R$\u00a0')
const bloco = (a) => `<span class="ci k-${a.classe}">${a.dia ? `<b>${a.dia}</b>${a.mes}` : a.cod}</span>`
const nav = [['house', 'Início', 'inicio'], ['wallet', 'Carteira', 'carteira'], ['compass', 'Descobrir'], ['receipt', 'Ordens'], ['scales', 'Mudanças']]
const trilho = (at) => `<aside class="tr"><div class="logo">${marca('simbolo-mono.svg')}</div><nav>${nav.map(([i, t, h], k) => `<a href="${h ? h + '.html' : '#'}"${k === at ? ' class="on" aria-current="page"' : ''}>${ic(i, 26, k === at ? 'fill' : 'bold')}${t}</a>`).join('')}</nav><div class="pe"><a href="#">${ic('user', 26, 'bold')}Marina</a></div></aside>`
const barra = (at) => `<nav class="bx">${[nav[0], nav[1], nav[2], nav[3], ['user', 'Perfil']].map(([i, t, h], k) => `<a href="${h ? h + '-celular.html' : '#'}"${k === at ? ' class="on" aria-current="page"' : ''}>${ic(i, 24, k === at ? 'fill' : 'bold')}${t}</a>`).join('')}</nav>`
const topo = (d, btn = '', sino) => `<header class="topo"><button class="cart">Longo prazo ${ic('caret-down', 18, 'bold')}</button>${btn}<button class="rd" aria-label="Buscar">${ic('magnifying-glass', 22, 'bold')}</button><a class="rd${sino ? ' ab' : ''}" href="${sino ? 'inicio' : 'inicio-sino'}.html" aria-label="Avisos, ${d.novos} novos">${ic('bell', 22, sino ? 'fill' : 'bold')}<b>${d.novos}</b></a></header>`
const valor = (d, frase, curto) => `<div class="val"><h1>${rs(d.total)}</h1><button aria-label="Ocultar valores">${ic('eye', 22, 'bold')}</button></div><p class="fr">${frase}</p><p class="q">${curto ? d.precoCurto : d.preco}</p>`
const frHoje = (d, curto) => `<b class="${cls(d.hoje)}">${rsS(d.hoje)} ${d.frase}</b>${curto ? `. ${d.porqueCurto}` : ` (${pS(d.hojePct, 2)}). ${d.porque}`}`

const agora = (d, n = 9) => `<section class="ag"><h2>Para ver agora</h2><ul class="av">${d.agora.slice(0, n).map((a, i) => `<li>${bloco(a)}<div><h3>${a.titulo}</h3><p>${nb(a.texto)}</p>${a.acao ? `<div class="ac"><button class="bt${i ? ' s' : ''}">${a.acao}</button>${a.acao2 ? `<button class="bt s">${a.acao2}</button>` : ''}</div>` : ''}</div></li>`).join('')}</ul></section>`

const barras = (d, n, H, nota = true) => {
  const l = d.meses.slice(-n), v = l.map((m) => m.rendeu ?? 0), mx = Math.max(...v), mn = Math.min(0, ...v), g = 100 / n
  const util = H - 22 - (mn < 0 ? 24 : 0), k = util / (mx - mn), z = 22 + mx * k, vazios = l.filter((m) => m.valor === undefined).length
  return `<section class="rd-m"><h2>Quanto rendeu em cada mês</h2><div class="mes"><div class="bars" style="height:${H}px"><i class="zero" style="top:${z}px"></i>${vazios ? `<em style="left:4px;width:${Math.max(vazios * g, 17)}%;bottom:${H - z + 10}px">${d.comecou}</em>` : ''}${l.map((m, i) => { if (m.valor === undefined) return ''; const p = m.rendeu >= 0, h = Math.max(Math.abs(m.rendeu) * k, 3); return `<b class="${p ? 'p' : 'n'}" style="left:calc(${i * g}% + 3px);width:calc(${g}% - 6px);height:${h}px;top:${p ? z - h : z + 2}px"></b><span style="left:${i * g}%;width:${g}%;top:${p ? z - h - 21 : z + h + 4}px">${nS(m.rendeu, 0)}</span>` }).join('')}</div>
  <div class="ln" style="grid-template-columns:repeat(${n},1fr)">${l.map((m, i) => `<span class="${i === n - 1 ? 'hj' : m.valor === undefined ? 'vz' : ''}"><b>${m.mes}</b>${m.valor === undefined ? '&nbsp;' : mil(m.valor)}</span>`).join('')}</div></div>${nota ? '<p class="ob">Com os proventos recebidos. Embaixo de cada mês, o valor da carteira em mil reais. Dezembro vai até hoje.</p>' : ''}</section>` }

const futuro = (d, H) => {
  const mx = Math.max(...d.faixas.map((f) => f.sobe)), mn = Math.min(...d.faixas.map((f) => f.cai)), q = (H - 4) / (mx - mn), z = mx * q, m = (v) => Math.abs(v) >= 1000 ? `${mil(v)} mil` : `R$\u00a0${num(Math.abs(v), 0)}`
  const cx = (x, i) => { const s = x.sobe * q, c = -x.cai * q; return `<div class="cx c${i}"><b class="s" style="top:${z - s}px;height:${s - 1}px"${s < 34 ? ' data-f' : ''}><span>+${m(x.sobe)}</span></b><b class="q" style="top:${z + 2}px;height:${Math.max(c, 30)}px"><span>−${m(x.cai)}</span></b></div>` }
  return `<section class="fu"><h2>Para onde pode ir</h2><div class="fut" style="height:${H + 6}px"><i class="zero" style="top:${z}px"></i><em style="top:${z - 11}px">hoje</em>${d.faixas.map(cx).join('')}</div><div class="fl"><span class="c0"><b>em 1 mês</b>até ${d.faixas[0].ate}</span><span class="c1"><b>em 3 meses</b>até ${d.faixas[1].ate}</span></div><p class="ob">Em 8 de cada 10 vezes, a variação fica dentro dos blocos. Vale para ${d.coberto}% da carteira: fundos não têm projeção. Não é promessa e não conta depósitos novos.</p></section>` }

const mexeu = (d, n = 8) => { const l = d.itens.filter((i) => i.varDia); if (l.length < 2) return ''
  const s = [...l].sort((a, b) => Math.abs(b.varDia) - Math.abs(a.varDia)).slice(0, n).sort((a, b) => b.varDia - a.varDia), m = Math.max(...s.map((i) => Math.abs(i.varDia)))
  return `<section class="mx"><h2>${d.mexeu}</h2><div class="ctr">${s.map((i) => `<div><span class="tk k-${i.classe}">${i.cod}</span><i class="bz"><u class="${cls(i.varDia)}" style="width:${(Math.abs(i.varDia) / m) * 50}%"></u></i><b class="${cls(i.varDia)}">${nS(i.varDia)}</b><small>${pS(i.dia, 2)}</small></div>`).join('')}</div><p class="ob">${d.nota}</p></section>` }

const cair = (d) => `<section class="cr"><h2>Vai cair na conta</h2><ul>${d.cair.map(([dia, mes, c, n, t, v]) => `<li><span class="ci k-${c}"><b>${dia}</b>${mes}</span><div><b>${n}</b><small>${t}</small></div><strong>${nb(v)}</strong></li>`).join('')}</ul></section>`

const conta = (d) => { const a = d.ano, t = [], p = (op, v, tx, k = '') => t.push(`${op ? `<em>${op}</em>` : ''}<div class="${k}"><b>${rs(v, 0)}</b><span>${tx}</span></div>`)
  if (a.inicio > 0) p('', a.inicio, 'em 31/12/2025')
  p(a.inicio > 0 ? '+' : '', a.colocou, 'que você colocou'); p('+', a.rendeu, 'que o dinheiro rendeu', 'up')
  if (a.proventos > 0) p('−', a.proventos, 'de proventos, já na sua conta')
  p('=', d.total, 'na carteira hoje', 'hj')
  return `<section class="cta"><h2>2026 em uma conta</h2><div class="eq">${t.join('')}</div><p>Os mesmos depósitos, a 100% do CDI, teriam rendido cerca de ${rs(d.cdi, 0)}: ${rs(d.cdi - a.rendeu, 0)} a mais, antes do imposto.</p></section>` }

const painel = (d) => `<div class="pop" role="dialog" aria-label="Avisos"><header><h2>Avisos</h2><button>Marcar todos como lidos</button></header>
<h4>Para ver agora</h4><ul class="cu">${d.agora.map((a) => `<li class="nv">${bloco(a)}<h3>${a.titulo}</h3>${ic('caret-right', 18, 'bold')}</li>`).join('')}</ul>
<h4>Novidades da sua carteira</h4><ul>${d.avisos.map((a) => `<li${a.novo ? ' class="nv"' : ''}>${bloco(a)}<div><h3>${a.titulo}</h3><p>${nb(a.texto)}</p></div><time>${a.data}</time></li>`).join('')}</ul></div>`

const inicio = (d, { tema = 'claro', sino, classe = '' } = {}) => pagina({ dir: 'final', titulo: 'Início', tema, classe, corpo: `<div class="app">${trilho(0)}<main>${topo(d, '', sino)}
<div class="g1"><div>${valor(d, frHoje(d))}${barras(d, 12, mexeu(d) ? 196 : 290)}</div>${mexeu(d) ? agora(d) : `<div>${agora(d)}${cair(d)}</div>`}</div>
${mexeu(d) ? `<div class="g2">${futuro(d, 176)}${mexeu(d)}${cair(d)}</div>${conta(d)}` : `<div class="g2 dois">${futuro(d, 176)}${conta(d)}</div>`}</main></div>${sino ? painel(d) : ''}` })

const abas = `<nav class="abas"><a class="on" aria-current="page">O que tenho</a><a>Desempenho</a><a>Proventos</a><a>Risco</a><a>Vendas e imposto</a></nav>`
const sub = (i) => i.classe === 'rf' ? `${i.nome}, vence ${i.vence}` : i.classe === 'fundos' ? `${num(i.cotas, 3)} cotas × ${num(i.cota, 4)} em ${i.dataCota}` : `${i.nome}, ${i.qtd} × ${num(i.preco)}`
const bl = (c, tag = 'button') => `<${tag} class="blc k-${c.id}"${tag === 'button' ? ` aria-pressed="false" data-c="${c.id}"` : ''}><h2>${c.nome}<i>${pct(c.peso)}</i></h2><div><b>${rs(c.valor)}</b><span>${rsS(c.res)}<u> de resultado</u></span></div></${tag}>`
const linha = (i, sel, det) => `<li${sel ? ' class="sel" aria-current="true"' : ''}><a href="${sel ? 'carteira' : 'carteira-detalhe'}.html"><span class="n"><b>${i.cod}</b><small>${det && i.classe === 'fundos' ? `${num(i.cotas, 3)} cotas` : sub(i)}</small></span><span>${num(i.aplicado)}</span><span><b>${num(i.valor)}</b>${i.basis === 'custo' && !det ? '<small>valor aplicado</small>' : ''}</span>${i.res === null ? `<span class="tx">${det ? 'Sem taxa' : 'Informar taxa'}</span>` : `<span class="${cls(i.res)}">${nS(i.res)}${det ? '' : `<small>${pS(i.resPct)}</small>`}</span>`}<span class="${i.dia === undefined ? '' : cls(i.dia)}">${i.dia === undefined ? '' : pS(i.dia, 2)}</span><span>${pct(i.peso)}</span></a></li>`
const ficha = (d) => { const i = d.itens.find((x) => x.cod === d.detalhe.cod && x.nome === d.detalhe.emissor)
  return `<aside class="fi"><header class="k-${i.classe}"><div><h2>LCI Banco Litoral</h2><a href="carteira.html" aria-label="Fechar">${ic('x', 20, 'bold')}</a></div><b>${rs(i.valor)}</b><span>valor de 29/12</span></header>
<div class="ven"><span class="ci k-${i.classe}"><b>22</b>jan</span><p><b>Vence em 23 dias.</b> Cerca de R$\u00a08.690 voltam para a sua conta, sem imposto de renda.</p></div>
<div class="pz"><i><u style="width:${i.passou * 100}%"></u></i><span>22/01/2026<br>você aplicou</span><span>22/01/2027<br>vence</span></div>
<dl><dt>Você aplicou</dt><dd>${rs(i.aplicado)}</dd><dt>Resultado</dt><dd class="up">${rsS(i.res)} (${pS(i.resPct)})</dd><dt>Rende</dt><dd>${i.taxa}</dd><dt>Peso na carteira</dt><dd>${pct(i.peso)}</dd><dt>De onde veio</dt><dd>Planilha da B3, 30/12</dd></dl>
<div class="ac"><button class="bt s">Corrigir dados</button></div></aside>` }
const filtro = `<script>document.querySelectorAll('.blc[data-c]').forEach(b=>b.onclick=()=>{const on=b.getAttribute('aria-pressed')!=='true';document.querySelectorAll('.blc[data-c]').forEach(x=>x.setAttribute('aria-pressed',x===b&&on));document.querySelectorAll('.gr').forEach(g=>g.classList.toggle('fora',on&&!g.contains(b)))})</script>`
const notaT = (d) => `Resultado: valor de hoje menos o que você aplicou, sem contar proventos nem imposto. Em “${d.coluna}”, só o que tem preço de bolsa.${d.itens.some((i) => i.basis === 'custo') ? ' Papel sem taxa conta pelo valor aplicado.' : ''} Toque em um bloco para ver só aquele tipo.`
const carteira = (d, { tema = 'claro', det, classe = '' } = {}) => pagina({ dir: 'final', titulo: 'Carteira', tema, classe, corpo: `<div class="app">${trilho(1)}<main>${topo(d, `<button class="bt s">Atualizar pela B3</button><button class="bt">${ic('plus', 18, 'bold')}Adicionar</button>`)}
${valor(d, `<b class="${cls(d.res)}">${rsS(d.res)}</b> desde que você comprou (${pS((d.res / d.aplicado) * 100)}).`)}${abas}
<div class="ct${det ? ' det' : ''}"><div class="tb"><div class="hd"><span></span><div><span>Papel</span><span>Você aplicou</span><span>Vale hoje</span><span>Resultado</span><span>${d.coluna}</span><span>Peso</span></div></div>
${d.classes.map((c) => `<section class="gr" id="${c.id}">${bl(c)}<ul>${c.itens.map((i) => linha(i, det && i.cod === d.detalhe.cod, det)).join('')}</ul></section>`).join('')}
<div class="tt"><span></span><div><span>Total</span><span>${num(d.aplicado)}</span><span>${num(d.total)}</span><span class="${cls(d.res)}">${nS(d.res)}</span><span class="${cls(d.hoje)}">${pS(d.hojePct, 2)}</span><span>100%</span></div></div><p class="ob">${notaT(d)}</p></div>${det ? ficha(d) : ''}</div></main></div>${filtro}` })

const inicioCel = (d) => pagina({ dir: 'final', titulo: 'Início no celular', classe: 'cel', corpo: `<main>${topo(d)}${valor(d, frHoje(d, true), true)}${agora(d, 2)}${barras(d, 6, 176)}${futuro(d, 160)}${mexeu(d, 5)}${cair(d)}${conta(d)}</main>${barra(0)}` })
const carteiraCel = (d) => pagina({ dir: 'final', titulo: 'Carteira no celular', classe: 'cel', corpo: `<main>${topo(d, `<button class="rd ad" aria-label="Adicionar">${ic('plus', 22, 'bold')}</button>`)}${valor(d, `<b class="${cls(d.res)}">${rsS(d.res)}</b> desde que você comprou.`, true)}${abas}
${d.classes.map((c) => `<section class="gr" id="${c.id}">${bl(c, 'header')}<ul>${c.itens.map((i) => `<li><a href="#"><span class="n"><b>${i.cod}</b><small>${sub(i)}</small></span><span><b>${num(i.valor)}</b>${i.res === null ? '<small class="tx">Informar taxa</small>' : `<small class="${cls(i.res)}">${nS(i.res)}</small>`}</span></a></li>`).join('')}</ul></section>`).join('')}<p class="ob">Embaixo de cada valor, o resultado em reais desde a compra, sem contar proventos nem imposto.</p></main>${barra(1)}` })

export default {
  'inicio': inicio(grande), 'inicio-sino': inicio(grande, { sino: true }), 'inicio-escuro': inicio(grandeFechado, { tema: 'escuro' }),
  'inicio-pequena': inicio(pequena), 'inicio-lateral-petroleo': inicio(grande, { classe: 'lat-p' }), 'inicio-celular': inicioCel(grande),
  'carteira': carteira(grande), 'carteira-detalhe': carteira(grande, { det: true }), 'carteira-escuro': carteira(grandeFechado, { tema: 'escuro' }),
  'carteira-pequena': carteira(pequena), 'carteira-celular': carteiraCel(grande),
}
