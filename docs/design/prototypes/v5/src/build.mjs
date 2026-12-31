// node docs/design/prototypes/v5/src/build.mjs  → gera os .html desta pasta (sem dependências)
import fs from 'node:fs'
const out = new URL('../', import.meta.url), so = process.argv[2]
let n = 0
for (const x of ['a', 'b', 'c']) {
  if ((so && so !== x) || !fs.existsSync(new URL(x + '.mjs', import.meta.url))) continue
  for (const [nome, html] of Object.entries((await import(`./${x}.mjs`)).default)) { fs.writeFileSync(new URL(nome + '.html', out), html); n++ }
}
if (!so || so === 'final') for (const [nome, html] of Object.entries((await import('./final.mjs')).default)) { fs.writeFileSync(new URL('final/' + nome + '.html', out), html); n++ }
console.log(n, 'telas geradas')
if (!so || so === 'noticias') for (const [nome, html] of Object.entries((await import('./noticias.mjs')).default)) { fs.writeFileSync(new URL('noticias/' + nome + '.html', out), html); console.log('noticias/' + nome) }
if (!so || so === 'desempenho-risco') for (const [nome, html] of Object.entries((await import('./desempenho-risco.mjs')).default)) { fs.writeFileSync(new URL('desempenho-risco/' + nome + '.html', out), html); console.log('desempenho-risco/' + nome) }
