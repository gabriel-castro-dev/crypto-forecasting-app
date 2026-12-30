// node docs/design/prototypes/v4/src/build.mjs  → gera os .html desta pasta (sem dependências)
import fs from 'node:fs'
import { P } from './pages.mjs'
const out = new URL('../', import.meta.url)
for (const [n, h] of Object.entries(P)) fs.writeFileSync(new URL(n + '.html', out), h.replace(/R\$ (?=[\d<•])/g, 'R$\u00a0'))
console.log(Object.keys(P).length, 'telas geradas')
