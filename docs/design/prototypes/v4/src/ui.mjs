import fs from 'node:fs'
const lu = JSON.parse(fs.readFileSync(new URL('./icons.json', import.meta.url)))
export const i = (n, c = '') => { if (!lu[n]) throw new Error('ícone ' + n); return `<svg class="i ${c}" viewBox="0 0 24 24" aria-hidden="true">${lu[n]}</svg>` }
export const both = (d, m) => `<div class="only-d">${d}</div><div class="only-m">${m}</div>`
import { pct, brl } from './data.mjs'
export const varp = (v, d = 2, extra = '') => v === 0 ? `<span class="num">0,00%</span>` : `<span class="${v > 0 ? 'up' : 'down'} num"><span aria-hidden="true">${v > 0 ? '▲' : '▼'}</span> ${pct(v, d)}${extra}</span>`
export const fresh = (t = 'Preços do fechamento de ontem, 29/12') => `<span class="fresh">${i('clock', 's')}${t}</span>`
export const help = (t) => `<button class="help" type="button" aria-label="O que é: ${t}">${i('circle-question-mark', 's')}</button>`
export const btn = (t, k = 'p', { ic, href, cls = '', attr = '' } = {}) => href ? `<a class="btn ${k} ${cls}" href="${href}" ${attr}>${ic ? i(ic) : ''}${t}</a>` : `<button class="btn ${k} ${cls}" type="button" ${attr}>${ic ? i(ic) : ''}${t}</button>`
export const seg = (items, on, { w = '', label = '' } = {}) => `<div class="seg ${w}" role="group" aria-label="${label}">${items.map(x => { const [t, h] = [].concat(x); return h ? `<a href="${h}" ${t === on ? 'aria-current="true"' : ''}>${t}</a>` : `<button type="button" aria-pressed="${t === on}">${t}</button>` }).join('')}</div>`
export const note = (ic, title, body, { k = '', acts = '', tag = 'h2' } = {}) => `<section class="note ${k}" ${k === 'bad' ? 'role="alert"' : ''}>${i(ic)}<${tag}>${title}</${tag}>${body ? `<p>${body}</p>` : ''}${acts ? `<div class="row">${acts}</div>` : ''}</section>`

const NAV = [['Início', 'house', 'inicio.html'], ['Carteira', 'wallet', 'carteira.html'], ['Descobrir', 'compass', 'descobrir.html'], ['Ordens', 'receipt-text', 'ordens.html']]
const root = (d) => d ? '../' : ''
export function head(title, d) {
  return `<!doctype html>
<html lang="pt-BR" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${title} · Investclaro (protótipo)</title><link rel="icon" href="${root(d)}../../brand/favicon.svg"><link rel="stylesheet" href="${root(d)}tokens.css"><link rel="stylesheet" href="${root(d)}app.css"><script src="${root(d)}proto.js"></script></head>`
}
const marca = (d, dark) => `${root(d)}../../brand/horizontal-${dark ? 'escuro' : 'claro'}.svg`
export function page({ title, on, body, d = '', back, search = true, h1 = true, acts = '', mud = false, faixa = 'Protótipo com dados de exemplo' }) {
  const lado = mud ? [...NAV, ['Mudanças', 'landmark', 'mudancas.html']] : NAV
  const logo = `<img class="lg" src="${marca(d)}" data-claro="${marca(d)}" data-escuro="${marca(d, 1)}" alt="Investclaro">`
  return `${head(title, d)}
<body><a class="skip" href="#conteudo">Ir para o conteúdo</a><div class="proto">${faixa}</div>
<div class="shell"><aside class="side"><div><a class="brand" href="${root(d)}inicio.html" aria-label="Investclaro, início">${logo}</a>
<nav aria-label="Principal">${lado.map(([t, ic, h]) => `<a class="nav" href="${root(d)}${h}" ${on === t ? 'aria-current="page"' : ''}>${i(ic)}<span>${t}</span></a>`).join('')}</nav>
<div class="foot"><button class="nav" type="button" data-tema>${i('moon', 'so-claro')}${i('sun', 'so-escuro')}<span>Tema escuro</span></button><a class="nav" href="${root(d)}perfil.html" ${on === 'Perfil' ? 'aria-current="page"' : ''}>${i('user-round')}<span>Marina Duarte</span></a></div></div></aside>
<header class="mbar">${back ? `<a class="ib" style="margin-left:-12px" href="${back[1]}" aria-label="Voltar para ${back[0]}">${i('arrow-left')}</a><span class="t">${h1 === true || !h1 ? title : h1}</span>` : logo}<a class="ib" href="${root(d)}descobrir.html" aria-label="Buscar ativo">${i('search')}</a></header>
<main class="main" id="conteudo">${h1 || search ? `<div class="top ${back || !h1 ? 'hide-m' : ''}">${back ? `<a class="back" href="${back[1]}">${i('arrow-left', 's')}${back[0]}</a>` : ''}${h1 ? `<h1 ${back ? 'style="font-size:1.375rem"' : ''}>${h1 === true ? title : h1}</h1>` : '<span style="margin-right:auto"></span>'}${acts}${search ? `<a class="inp search" href="${root(d)}descobrir.html">${i('search', 's')}Buscar ação, FII, ETF…<span class="kbd">/</span></a>` : ''}</div>` : ''}
${body}</main>
<nav class="tabbar" aria-label="Principal">${[...NAV, ['Perfil', 'user-round', 'perfil.html']].map(([t, ic, h]) => `<a href="${root(d)}${h}" ${on === t ? 'aria-current="page"' : ''}>${i(ic)}${t}</a>`).join('')}</nav></div></body></html>
`
}
export function auth({ title, body, frase }) {
  return `${head(title)}<body><div class="proto">Protótipo com dados de exemplo</div><div class="auth"><div class="art"><img src="../../brand/horizontal-escuro.svg" alt="Investclaro" style="height:40px;align-self:flex-start"><img class="o" src="../../brand/simbolo-escuro.svg" alt=""><div><p>Veja o que você tem, o que mudou e o que pode acontecer.</p><div class="meta" style="color:#C9D8DB;margin-top:14px">Gratuito e de código aberto.</div></div></div><main class="form">${frase ? '<p class="frase only-m">Veja o que você tem, o que mudou e o que pode acontecer.</p>' : ''}${body}</main></div></body></html>\n`
}
export const money = brl
