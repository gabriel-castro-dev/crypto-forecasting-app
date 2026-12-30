import fs from 'node:fs'
const svgs = JSON.parse(fs.readFileSync(new URL('./icones.json', import.meta.url)))
export const ic = (n, s = 20, w = 'regular') => { if (!svgs[`${n}:${w}`]) throw new Error('ícone ' + n); return `<svg class="ic" width="${s}" height="${s}" viewBox="0 0 256 256" fill="currentColor" aria-hidden="true">${svgs[`${n}:${w}`]}</svg>` }
const f = (n, d) => Math.abs(n).toLocaleString('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d })
const NB = '\u00a0'
export const num = (n, d = 2) => (n < 0 ? '−' : '') + f(n, d)
export const rs = (n, d = 2) => (n < 0 ? '−' : '') + 'R$' + NB + f(n, d)
export const rsS = (n, d = 2) => (n < 0 ? '−' : '+') + 'R$' + NB + f(n, d)
export const nS = (n, d = 2) => (Math.abs(n) < 0.5 / 10 ** d ? '' : n < 0 ? '−' : '+') + f(n, d)
export const pct = (n, d = 1) => (n < 0 ? '−' : '') + f(n, d) + '%'
export const pS = (n, d = 1) => (Math.abs(n) < 0.5 / 10 ** d ? '' : n < 0 ? '−' : '+') + f(n, d) + '%'
export const mil = (n, d = 1) => f(n / 1000, d)
export const cls = (n) => (n > 0 ? 'up' : n < 0 ? 'down' : '')
export const marca = (arq) => fs.readFileSync(new URL('../../../brand/' + arq, import.meta.url), 'utf8').replace(/<\?xml.*?\?>/, '')
export const pagina = ({ dir, titulo, corpo, tema = 'claro', classe = '' }) => `<!doctype html>
<html lang="pt-BR" data-tema="${tema}"${tema === 'escuro' ? ' data-theme="dark"' : ''}>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${titulo} · Investclaro (direção ${dir.toUpperCase()}, dados de exemplo)</title>
<link rel="stylesheet" href="${dir}.css"></head>
<body class="${classe}">
${corpo}
</body></html>
`
