// Tela Notícias e o resumo do dia no Início. Usa as peças do visual final; o CSS próprio está em noticias/noticias.css.
import { grande, pequena } from './dados-final.mjs'
import * as D from './dados-noticias.mjs'
import final, { H } from './final.mjs'

const { ic, u, nb, cls, pS, rsS } = H
const fora = `<span class="vo">, abre em outra aba</span>`, seta = ic('arrow-square-out', 20, 'bold')
// Notícias ocupa o lugar de Mudanças na barra lateral e o de Perfil na barra do celular.
const novoNav = (html, on) => html
  .replace(/<a href="#">(<svg(?:(?!<\/svg>).)*<\/svg>)Mudanças<\/a>/s, `<a href="noticias.html"${on ? ' class="on" aria-current="page"' : ''}>${ic('newspaper', 26, on ? 'fill' : 'bold')}Notícias</a>`)
  .replace(/(<nav class="bx">.*?)<a href="#">(<svg(?:(?!<\/svg>).)*<\/svg>)Perfil<\/a>/s, `$1<a href="noticias-celular.html"${on ? ' class="on" aria-current="page"' : ''}>${ic('newspaper', 24, on ? 'fill' : 'bold')}Notícias</a>`)
const pagina = (o) => novoNav(H.pagina({ dir: 'final', ...o }), o.on).replace('href="final.css"', 'href="../final/final.css"><link rel="stylesheet" href="noticias.css"').replace('direção FINAL, ', '')
const topo = (n) => `<header class="topo"><p class="h1">Notícias</p><button class="rd" aria-label="Buscar">${ic('magnifying-glass', 22, 'bold')}</button><a class="rd" href="#" aria-label="Avisos, ${n} novos">${ic('bell', 22, 'bold')}<b>${n}</b></a></header>`

const verbo = (p) => Math.abs(p) < 0.05 ? 'A bolsa ficou parada' : `A bolsa ${p > 0 ? 'subiu' : 'caiu'} ${u.pct(Math.abs(p), 2)}`
const meus = (d, x) => d.itens.filter((i) => i.varDia).map((i) => { const p = x.meus?.[i.cod]; return p === undefined ? { cod: i.cod, classe: i.classe, p: i.dia, rs: i.varDia, v: i.valor } : { cod: i.cod, classe: i.classe, p, rs: i.valor * p / 100, v: i.valor * (1 + p / 100) } })
const soma = (m) => { const r = m.reduce((s, i) => s + i.rs, 0), v = m.reduce((s, i) => s + i.v, 0); return { rs: r, p: (r / (v - r)) * 100 } }

const efeito = (d, x, curto) => { const m = meus(d, x), s = soma(m)
  if (m.length === 1) return `O seu ${m[0].cod} foi junto: <b class="${cls(s.rs)}">${rsS(s.rs)}</b> (${pS(s.p, 2)}).`
  return `A sua parte na bolsa ${s.rs > 0 ? 'subiu' : 'caiu'} ${u.pct(Math.abs(s.p), 2)}: <b class="${cls(s.rs)}">${rsS(s.rs)}</b>.${x.meus ? '' : ' ' + (curto ? d.porqueCurto : d.porque)}` }

/** Afasta etiquetas vizinhas o mínimo possível, sem trocar a ordem: junta quem se sobrepõe e centraliza o grupo no ponto médio dele. */
const afasta = (l, min, max) => { l.sort((a, b) => a.p - b.p); let o = 0; const g = []
  for (const [k, i] of l.entries()) { if (k) o += (l[k - 1].w + i.w) / 2; i.o = o; g.push({ s: i.x - o, n: 1, l: [i] }); while (g.length > 1 && g.at(-2).s / g.at(-2).n > g.at(-1).s / g.at(-1).n) { const c = g.pop(), q = g.at(-1); q.s += c.s; q.n += c.n; q.l.push(...c.l) } }
  const a = min + l[0].w / 2, b = max - l.at(-1).w / 2 - o
  for (const c of g) for (const i of c.l) i.y = i.o + Math.min(b, Math.max(a, c.s / c.n)) }
/** O dia em uma linha: em cima, os extremos da bolsa; embaixo, o que a pessoa tem; no meio, o Ibovespa. Sempre uma fileira de cada lado. */
const regua = (d, x, W = 1256) => {
  const m = meus(d, x).sort((a, b) => Math.abs(b.rs) - Math.abs(a.rs)).slice(0, 6), b = [...x.altas, ...x.baixas].map(([cod, p]) => ({ cod, p, classe: 'acoes' }))
  const L = 128, todos = [...b, ...m].map((i) => i.p), mn = Math.min(-1, ...todos), mx = Math.max(1, ...todos), X = (p) => L + 40 + (p - mn) / (mx - mn) * (W - L - 80), pc = (v) => (v / W * 100).toFixed(2) + '%'
  const ib = { ibov: 1, p: x.ibov.pct, w: 172 }, E = 82
  for (const i of [...b, ...m, ib]) { i.x = X(i.p); i.w ??= 86 }
  afasta([...b, ib], L, W + 6); afasta(m, L, W + 6)
  const fio = (i, em) => `<path d="M${i.x},${E}V${em ? E - 8 : E + 8}L${i.y},${em ? E - 24 : E + 24}"/>`
  const ficha = (i, em) => `<li style="left:${pc(i.y)};top:${em ? 0 : E + 24}px"><a href="#"><span class="tk k-${i.classe}">${i.cod}</span><b class="${cls(i.p)}">${pS(i.p, 2)}</b></a></li>`
  return `<div class="reg"><svg viewBox="0 0 ${W} 164" preserveAspectRatio="none" aria-hidden="true">${b.map((i) => fio(i, 1)).join('')}${fio(ib, 1)}${m.map((i) => fio(i)).join('')}</svg>
<i class="ex n" style="left:${pc(L)};width:${pc(X(0) - L)};top:${E}px"></i><i class="ex p" style="left:${pc(X(0))};right:0;top:${E}px"></i>${[...b, ...m].map((i) => `<i class="pto" style="left:${pc(i.x)};top:${E}px"></i>`).join('')}
<h3 style="top:4px">Na bolsa</h3><ul aria-label="Maiores altas e baixas da bolsa">${b.sort((a, c) => c.p - a.p).map((i) => ficha(i, 1)).join('')}</ul>
<p class="ib" style="left:${pc(ib.y)};top:0">Ibovespa<b class="${cls(ib.p)}">${pS(ib.p, 2)}</b></p><i class="sol" style="left:${pc(ib.x)};top:${E}px"></i>
<h3 style="top:${E + 28}px">Na sua carteira</h3><ul aria-label="Na sua carteira">${m.sort((a, c) => c.p - a.p).map((i) => ficha(i)).join('')}</ul></div>` }

const nums = (x) => `<dl class="nd"><div><dt>Ibovespa</dt><dd>${x.ibov.pontos}</dd><dd>pontos</dd></div><div><dt>Dólar</dt><dd>${nb(x.dolar.valor)}</dd><dd>${pS(x.dolar.pct, 2)}</dd></div></dl>`
const oDia = (d, x) => `<section class="dia" data-s="tudo"><div class="dt1"><div><h1>${x.titulo ?? `${verbo(x.ibov.pct)} ${x.quando}`}</h1><p class="fr">${x.aviso ?? efeito(d, x)}</p><p class="q">${x.data}${x.aviso ? ` ${efeito(d, x)}` : ''}</p></div>${nums(x)}</div>
${regua(d, x)}<p class="ob">${x.legenda} ${meus(d, x).length > 1 ? 'Embaixo, os seus papéis que mais mudaram o valor da carteira.' : 'Renda fixa e fundos não têm preço de pregão.'}</p></section>`
const oDiaCel = (d, x) => `<section class="dia" data-s="tudo"><h1>${x.titulo ?? `${verbo(x.ibov.pct)} ${x.quando}`}</h1><p class="fr">${x.aviso ?? efeito(d, x, 1)}</p><p class="q">${x.curta ?? x.data}</p>${nums(x)}
<div class="ab">${[['Subiram mais', x.altas], ['Caíram mais', x.baixas]].map(([t, l]) => `<div><h3>${t}</h3><ul>${l.slice(0, 3).map(([c, p]) => `<li><a href="#"><span class="tk k-acoes">${c}</span><b class="${cls(p)}">${pS(p, 2)}</b></a></li>`).join('')}</ul></div>`).join('')}</div></section>`

const ASS = [['tudo', 'Tudo'], ['carteira', 'Da sua carteira'], ['dividendos', 'Dividendos'], ['economia', 'Economia e mundo'], ['analistas', 'Analistas'], ['regras', 'Regras e impostos']]
const filtros = (at) => `<nav class="abas" aria-label="Assunto">${ASS.map(([k, t]) => `<a href="${k === 'dividendos' ? 'noticias-dividendos' : 'noticias'}.html"${k === at ? ' class="on" aria-current="page"' : ''}>${t}</a>`).join('')}</nav>`
const mais = (t) => `<a class="lk mt" href="#">${t}</a>`
const manchete = (n) => `<li><a href="#"><span class="ci k-${n.classe}">${n.cod ?? n.p}</span><div><h3>${n.t}</h3><p>${n.f}, ${n.q}${n.mexe ? `. <span>Pode mexer com ${n.mexe}.</span>` : n.s ? `. ${n.s}` : ''}</p></div>${seta}${fora}</a></li>`

const daCarteira = (cel) => `<section data-s="carteira"><h2>Da sua carteira</h2><ul class="ls nt">${D.carteira.slice(0, cel ? 3 : 4).map(manchete).join('')}</ul>${mais('Ver mais da sua carteira')}</section>`
const daCarteiraVazia = () => `<section data-s="carteira"><h2>O que pode mexer com o que você tem</h2><p class="ap">Nenhuma notícia dos últimos 7 dias cita os seus papéis. Estas falam de assuntos que costumam mexer com eles.</p><ul class="ls nt">${D.economiaPequena.map(manchete).join('')}</ul></section>`
const prov = (l, meu) => `<ul>${l.map(([dia, mes, c, cod, , tipo, v, un, ate, , r]) => `<li><span class="ci k-${c}">${dia === '?' ? 'Sem<br>data' : `<b>${dia}</b>${mes}`}</span><div><b>${cod}</b><small>${meu ? `R$\u00a0${v === '0,1775' ? '0,1464' : v} por ${un}, ter\u00a0até\u00a0${ate}` : `${tipo}, ter até ${ate}`}</small></div><strong>${meu ? nb(r) : `R$\u00a0${v}`}<small>${meu ? 'você recebe' : `por ${un}`}</small></strong></li>`).join('')}</ul>`
const dividendos = (temMeu) => { const meu = D.proventos.filter((p) => p[10]), out = D.proventos.filter((p) => !p[10])
  return `<section class="cr dv" data-s="dividendos"><h2>Dividendos anunciados</h2><p class="ap">${temMeu ? '' : 'Nenhum dos seus papéis anunciou nos últimos 7 dias. '}No quadradinho, o dia do pagamento.</p>${temMeu ? `<h3>Para você</h3>${prov(meu, 1)}<h3>Outras empresas</h3>` : ''}${prov(out.slice(0, temMeu ? 2 : 4))}<a class="lk mt" href="noticias-dividendos.html">Ver os ${D.proventos.length} anúncios</a></section>` }
const economia = (l) => `<section class="ec" data-s="economia"><h2>Economia e mundo</h2><ul class="ls nt duas">${l.map(manchete).join('')}</ul>${mais('Ver mais de economia e mundo')}</section>`
const analistas = (n = 3) => `<section class="an" data-s="analistas"><h2>O que dizem os analistas</h2><p class="ap">É a opinião deles, publicada pelos jornais. Não é recomendação do Investclaro.</p><ul>${D.analistas.slice(0, n).map((a) => `<li><a href="#"><p>${a.f}, ${a.q}</p><h3>${a.t}</h3>${seta}${fora}</a></li>`).join('')}</ul></section>`
const regras = (pq) => `<section class="rg" data-s="regras"><h2>Regras e impostos</h2><ul class="ls">${D.regras.map((r) => pq ? { ...r, classe: 'nada', s: r.sp ?? r.s } : r).map((r) => `<li>${H.bloco(r)}<div><h3>${r.t}</h3><p>${r.s}</p></div></li>`).join('')}</ul>${mais('Ver todas as mudanças')}</section>`
const nota = '<p class="ob">Mostramos a manchete, o jornal e a data. A matéria abre no site do jornal. Atualizado hoje, às 02:40.</p>'

const tela = (d, x, { tema, pq } = {}) => pagina({ on: 1, titulo: 'Notícias', tema, classe: 'not', corpo: `<div class="app">${H.trilho(9)}<main>${topo(d.novos)}${oDia(d, x)}${filtros('tudo')}
<div class="g3 n1">${pq ? daCarteiraVazia() : daCarteira()}${dividendos(!pq)}</div>${economia(pq ? D.economia.filter((e) => !['Juros'].includes(e.p)).map(({ mexe, ...e }) => ({ ...e, classe: 'nada' })).slice(1, 5) : D.economia)}<div class="g3 n2">${analistas()}${regras(pq)}</div>${nota}</main></div>` })
const telaCel = (d, x) => pagina({ on: 1, titulo: 'Notícias no celular', classe: 'cel not', corpo: `<main>${topo(d.novos)}${oDiaCel(d, x)}${filtros('tudo')}${daCarteira(1)}${dividendos(1)}${economia(D.economia.slice(0, 3))}${analistas(2)}${regras()}${nota}</main>${H.barra(9)}` })

const tabela = (l) => l.map(([dia, mes, c, cod, nome, tipo, v, un, ate, pag, r]) => `<li${r ? ' class="meu"' : ''}><a href="#"><span class="ci k-${c}">${dia === '?' ? 'Sem<br>data' : `<b>${dia}</b>${mes}`}</span><span class="n"><b>${cod}</b><small>${nome}</small></span><span>${tipo}</span><span class="r">R$\u00a0${v}<small>por ${un}</small></span><span class="r">${ate}</span><span class="r">${pag}</span><span class="r">${r ? `<b>${nb(r)}</b>` : ''}</span></a></li>`).join('')
const telaDiv = () => pagina({ on: 1, titulo: 'Dividendos anunciados', classe: 'not', corpo: `<div class="app">${H.trilho(9)}<main>${topo(4)}${filtros('dividendos')}
<div class="cb2"><div><h1 class="hd1">3 dos seus papéis anunciaram pagamento</h1><p class="fr">Você deve receber <b>R$\u00a0130,79</b> em janeiro, já sem o imposto.</p></div><div class="tri" role="radiogroup" aria-label="Mostrar"><button role="radio" aria-checked="true">Todas</button><button role="radio" aria-checked="false">Só o que tenho</button></div></div>
<div class="tdv"><div class="dh"><span></span><span>Papel</span><span>Tipo</span><span class="r">Valor</span><span class="r">Ter até ${ic('question', 18, 'bold')}</span><span class="r">Pagamento</span><span class="r">Você recebe</span></div><h2 class="h2b">Da sua carteira</h2><ul>${tabela(D.proventos.filter((p) => p[10]))}</ul><h2 class="h2b">Outras empresas</h2><ul>${tabela(D.proventos.filter((p) => !p[10]))}</ul></div>
<p class="ob">Valor por ação ou cota, antes do imposto. Ter até: quem tem o papel no fim desse dia recebe. No dia seguinte, o preço costuma cair perto do valor pago. Anúncios dos últimos 7 dias.</p></main></div>` })

/** Início com o resumo: uma linha embaixo da data dos valores. */
const linha = `<a class="rdia" href="noticias.html">${ic('newspaper', 20, 'bold')}<span>Ibovespa <b class="up">+0,21%</b>, dólar <b>−0,35%</b>.</span> <u>Ver o dia</u></a>`
const comResumo = (h, on) => novoNav(h, 0).replace(/(<p class="q">.*?<\/p>)/s, `$1${linha}`).replace('href="final.css"', 'href="../final/final.css"><link rel="stylesheet" href="noticias.css"').replace('direção FINAL, ', '')
const perfilNoTopo = (h) => h.replace('</header>', `<a class="rd" href="#" aria-label="Perfil">${ic('user', 22, 'bold')}</a></header>`)

export default {
  'noticias': tela(grande, D.dia), 'noticias-escuro': tela(grande, D.dia, { tema: 'escuro' }), 'noticias-celular': telaCel(grande, D.dia),
  'noticias-pequena': tela(pequena, D.dia, { pq: 1 }), 'noticias-sem-pregao': tela(grande, D.semPregao).replaceAll(', ontem', ', 30/12').replace('Regra de imposto muda em 01/01', 'Regra de imposto vale desde 01/01'), 'noticias-dividendos': telaDiv(),
  'inicio-resumo': comResumo(final.inicio), 'inicio-resumo-celular': perfilNoTopo(comResumo(final['inicio-celular'])),
}
