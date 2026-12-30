// Direção C, Blocos: a carteira é um mapa. O tamanho do bloco é quanto dinheiro está ali.
import * as d from './dados.mjs'
import { ic, rs, rsS, num, nS, pct, pS, mil, cls, marca, pagina } from './util.mjs'

/** Divide o retângulo em pedaços com área proporcional ao valor, o mais quadrados possível. */
function mapa(l, x, y, w, h) {
  const s = [...l].sort((a, b) => b.valor - a.valor), tot = s.reduce((t, i) => t + i.valor, 0), out = []
  let r = { x, y, w, h }, k = (w * h) / tot, i = 0
  while (i < s.length) {
    const lado = Math.min(r.w, r.h); let linha = [], pior = Infinity
    for (; i < s.length; i++) {
      const t = [...linha, s[i]], a = t.reduce((q, z) => q + z.valor * k, 0), p = Math.max(...t.map((z) => { const f = a / lado, g = (z.valor * k) / f; return Math.max(f / g, g / f) }))
      if (p > pior) break
      linha = t; pior = p
    }
    const a = linha.reduce((q, z) => q + z.valor * k, 0), f = a / lado; let o = 0
    for (const z of linha) { const g = (z.valor * k) / f; out.push(r.w >= r.h ? { z, x: r.x, y: r.y + o, w: f, h: g } : { z, x: r.x + o, y: r.y, w: g, h: f }); o += g }
    r = r.w >= r.h ? { x: r.x + f, y: r.y, w: r.w - f, h: r.h } : { x: r.x, y: r.y + f, w: r.w, h: r.h - f }
  }
  return out
}
const curto = (i) => i.cod.replace('Tesouro IPCA+ 2035', 'Tesouro 2035').replace('Litoral Crédito Privado', 'Litoral').replace('Serra Azul Multimercado', 'Serra Azul')
const treemap = (W, H, topo = 46, dentro = true) => `<div class="map" style="width:${W}px;height:${H}px">${mapa(d.classes, 0, 0, W, H).map(({ z: c, x, y, w, h }) => {
  const ww = w - 5, hh = h - 5, uma = dentro && (ww > 210 || hh < 62), tp = uma ? topo - 6 : topo + 14
  return `<a href="c-carteira.html#${c.id}" class="bl k-${c.id}${hh < 40 ? ' mini' : ''}" style="left:${x}px;top:${y}px;width:${ww}px;height:${hh}px"><span class="tt${uma ? '' : ' em'}"><b>${c.nome}</b><i>${hh < 40 ? '' : dentro && ww > 210 ? rs(c.valor, 0) : mil(c.valor) + ' mil'}${dentro ? '' : `${hh < 40 ? '' : '<br>'}${pct(c.peso)}`}</i></span>${!dentro ? '' : hh < 62 ? '' : c.itens.length === 1 ? `<u class="um">${c.itens[0].cod}</u>` : mapa(c.itens, 6, tp, ww - 9, hh - tp - 3).map(({ z: i, x: a, y: b, w: e, h: g }) => `<u style="left:${a}px;top:${b}px;width:${e - 3}px;height:${g - 3}px">${curto(i)}${g > 58 && e > 58 ? `<small>${pct(i.peso)}</small>` : ''}</u>`).join('')}</a>`
}).join('')}</div>`

const escada = (n, W, H) => { const l = d.meses.slice(-n), mx = 1800, mn = -1200, z = (mx / (mx - mn)) * H, g = W / n
  return `<div class="mes" style="width:${W}px"><div class="bars" style="height:${H}px"><i class="zero" style="top:${z}px"></i>${l.map((m, i) => { const h = (Math.abs(m.rendeu) / (mx - mn)) * H, p = m.rendeu > 0; return `<b class="${p ? 'p' : 'n'}" style="left:${i * g + 3}px;width:${g - 6}px;height:${h}px;top:${p ? z - h : z + 2}px"></b><span class="${p ? 'p' : 'n'}" style="left:${i * g}px;width:${g}px;top:${p ? z - h - 22 : z + h + 5}px">${nS(m.rendeu, 0)}</span>` }).join('')}</div>
  <div class="ln" style="grid-template-columns:repeat(${n},1fr)">${l.map((m, i) => `<span${i === n - 1 ? ' class="hj"' : ''}><b>${m.mes}</b>${mil(m.valor)}</span>`).join('')}</div></div>` }
const futuro = (H) => { const mx = 7400, mn = -5200, z = (mx / (mx - mn)) * H, q = H / (mx - mn)
  return `<div class="fut" style="height:${H}px"><i class="zero" style="top:${z}px"></i><em style="top:${z - 10}px">hoje<br>${mil(d.total)} mil</em>${d.proj.map((p, i) => { const up = p.max - d.total, dn = d.total - p.min; return `<div class="cx" style="left:${i ? 60 : 24}%"><b class="s" style="top:${z - up * q}px;height:${up * q - 1}px"><span>+${mil(up)} mil</span></b><b class="q" style="top:${z + 2}px;height:${dn * q}px"><span>−${mil(dn)} mil</span></b></div>` }).join('')}</div><div class="fl"><span style="left:24%"><b>em 1 mês</b>até 30/01</span><span style="left:60%"><b>em 3 meses</b>até 30/03</span></div>` }

const nav = [['house', 'Início', 'c-inicio'], ['wallet', 'Carteira', 'c-carteira'], ['compass', 'Descobrir'], ['receipt', 'Ordens'], ['scales', 'Mudanças']]
const trilho = (at) => `<aside class="tr"><div class="logo">${marca('simbolo-mono.svg')}</div><nav>${nav.map(([i, t, h], k) => `<a href="${h ? h + '.html' : '#'}"${k === at ? ' class="on" aria-current="page"' : ''}>${ic(i, 26, k === at ? 'fill' : 'bold')}${t}</a>`).join('')}</nav><div class="pe"><a href="#">${ic('user', 26, 'bold')}Marina</a></div></aside>`
const topo = (btn = '') => `<header class="topo"><button class="cart">Longo prazo ${ic('caret-down', 18, 'bold')}</button>${btn}<button class="rd" aria-label="Buscar">${ic('magnifying-glass', 22, 'bold')}</button><button class="rd" aria-label="${d.novos} avisos novos">${ic('bell', 22, 'bold')}<b>${d.novos}</b></button></header>`
const valor = (t) => `<div class="val"><h1>${rs(d.total)}</h1><button aria-label="Ocultar valores">${ic('eye', 22, 'bold')}</button></div><p class="fr">${t}</p><p class="q">Bolsa às 14:05, com atraso de 15 min. Renda fixa e fundos: valor de 29/12.</p>`
const av = (l) => `<ul class="av">${l.map((a, i) => `<li><span class="ci ${{ PETR4: 'k-acoes', KNCR11: 'k-fiis' }[a.cod] ?? (a.tipo === 'Ordem' ? 'k-acoes' : 'k-rf')}">${a.dia ? `<b>${a.dia}</b>${a.mes}` : a.cod ?? 'WEGE3'}</span><div><h3>${a.titulo}</h3><p>${a.texto}</p>${a.acao ? `<div class="ac"><button class="bt${i ? ' s' : ''}">${a.acao}</button>${a.acao2 ? `<button class="bt s">${a.acao2}</button>` : ''}</div>` : ''}</div></li>`).join('')}</ul>`
const maior = d.proj[1]
const notaF = `Em 8 de cada 10 casos, o valor termina entre a ponta de cima e a de baixo. É estimativa, não promessa, e cobre ${d.cobertura}% da carteira.`
const notaC = `No ano, você colocou ${rs(d.ano.colocou, 0)} e o dinheiro rendeu ${rs(d.ano.rendeu, 0)}. No CDI teria rendido cerca de ${rs(d.ano.cdi, 0)}.`

const inicio = pagina({ dir: 'c', titulo: 'Início', corpo: `<div class="app">${trilho(0)}<main>${topo()}
<div class="g1"><div>${valor(`<b class="up">${rsS(d.hoje)} hoje</b>. ITUB4 puxou para cima; PETR4 e WEGE3 seguraram.`)}${treemap(780, 452)}</div><section><h2>Para ver agora</h2>${av([d.avisos[0], d.avisos[1], d.avisos[2], d.avisos[4]])}</section></div>
<div class="g2"><section><h2>Quanto rendeu em cada mês</h2>${escada(12, 780, 190)}<p class="ob">Embaixo de cada mês, o valor da carteira, em mil reais. ${notaC}</p></section><section><h2>Para onde pode ir</h2>${futuro(222)}<p class="ob">${notaF}</p></section></div></main></div>` })

const frase = (i) => i.classe === 'rf' ? (i.taxa ? `Rende ${i.taxa.replace('IPCA', 'inflação').replace('+', 'mais')}. Vence em ${i.vence}, ${i.falta.replace('em ', 'daqui a ')}.` : `Vence em ${i.vence}. Falta a taxa: por enquanto vale o que você aplicou.`)
  : i.classe === 'fundos' ? `${num(i.cotas, 3)} cotas de R$\u00a0${num(i.cota, 4)} em ${i.dataCota}. ${i.ir ? `IR estimado de ${rs(i.ir)}.` : 'Sem imposto a pagar hoje.'}`
  : `${i.qtd} ${i.classe === 'fiis' || i.classe === 'etfs' ? 'cotas' : i.classe === 'bdrs' ? 'BDRs' : 'ações'} a ${rs(i.preco)}, ${pS(i.dia, 2)} hoje. Você pagou ${rs(i.medio)} em média.`
const mxP = Math.max(...d.itens.map((i) => i.peso))
const carteira = pagina({ dir: 'c', titulo: 'Carteira', corpo: `<div class="app">${trilho(1)}<main>${topo(`<button class="bt s">Atualizar pela B3</button><button class="bt">${ic('plus', 18, 'bold')}Adicionar</button>`)}
${valor(`<b class="up">${rsS(d.resTotal)}</b> desde que você comprou (${pS((d.resTotal / d.aplicadoTotal) * 100)}).`)}
<nav class="abas"><a class="on" aria-current="page">O que tenho</a><a>Desempenho</a><a>Proventos</a><a>Risco</a><a>Vendas e imposto</a></nav>
<div class="fxs">${d.classes.map((c) => `<section id="${c.id}"><header class="k-${c.id}"><h2>${c.nome}</h2><div><b>${rs(c.valor)}</b><span>${pct(c.peso)} da carteira</span><span>${rsS(c.res)} desde a compra</span></div></header><ul>${c.itens.map((i) => `<li><div><h3>${i.cod}<small>${i.nome}</small></h3><p>${frase(i)}</p></div><i class="ps"><u class="k-${c.id}" style="width:${((i.peso / mxP) * 116).toFixed(1)}px"></u><small>${pct(i.peso)}</small></i><b>${rs(i.valor)}</b>${i.res === null ? '<a href="#">Informar taxa</a>' : `<span class="${cls(i.res)}">${rsS(i.res)}<small>${pS(i.resPct)}</small></span>`}</li>`).join('')}</ul></section>`).join('')}</div>
<p class="ob">A barra mostra o peso de cada papel na carteira. Resultado: valor de hoje menos o que você aplicou, sem contar proventos nem imposto.</p></main></div>` })

const cel = pagina({ dir: 'c', titulo: 'Início no celular', classe: 'cel', corpo: `<main>${topo()}<div class="val"><h1>${rs(d.total)}</h1><button aria-label="Ocultar valores">${ic('eye', 22, 'bold')}</button></div><p class="fr"><b class="up">${rsS(d.hoje)} hoje</b>. ITUB4 puxou para cima.</p><p class="q">Bolsa às 14:05. Renda fixa e fundos de 29/12.</p>${treemap(363, 372, 44, false)}
<section><h2>Para ver agora</h2>${av(d.avisos.slice(0, 3))}</section>
<section><h2>Quanto rendeu em cada mês</h2>${escada(6, 358, 170)}<p class="ob">Embaixo, o valor da carteira, em mil reais.</p></section>
<section><h2>Para onde pode ir</h2>${futuro(210)}<p class="ob">${notaF}</p></section></main><nav class="bx">${[nav[0], nav[1], nav[2], nav[3], ['user', 'Perfil']].map(([i, t], k) => `<a${k ? '' : ' class="on" aria-current="page"'}>${ic(i, 24, k ? 'bold' : 'fill')}${t}</a>`).join('')}</nav>` })

export default { 'c-inicio': inicio, 'c-carteira': carteira, 'c-inicio-celular': cel }
