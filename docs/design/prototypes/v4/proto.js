// Só para navegar no protótipo: tema, ocultar valores e opções de um grupo.
const T = localStorage.getItem('ic-tema') || new URLSearchParams(location.search).get('tema')
function tema(t) { document.documentElement.dataset.theme = t; document.querySelectorAll('.lg').forEach(x => x.src = x.dataset[t === 'dark' ? 'escuro' : 'claro']); document.querySelectorAll('[data-tema] span').forEach(x => x.textContent = t === 'dark' ? 'Tema claro' : 'Tema escuro') }
if (T) document.documentElement.dataset.theme = T
addEventListener('DOMContentLoaded', () => {
  if (T) tema(T)
  document.addEventListener('click', (e) => {
    if (e.target.closest('[data-tema]')) { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; localStorage.setItem('ic-tema', t); tema(t) }
    const b = e.target.closest('.seg button'); if (b) { [...b.parentNode.children].forEach(x => x.setAttribute('aria-pressed', x === b)); const g = b.closest('[data-troca]'); if (g && [...g.querySelectorAll('[data-op]')].some(x => x.dataset.op === b.textContent)) g.querySelectorAll('[data-op]').forEach(x => x.hidden = x.dataset.op !== b.textContent) }
    const o = e.target.closest('[data-ocultar]'); if (o) { const on = o.getAttribute('aria-pressed') !== 'true'; o.setAttribute('aria-pressed', on); document.querySelectorAll('[data-valor]').forEach(x => { x.dataset.v ??= x.textContent; x.textContent = on ? 'R$ ••••' : x.dataset.v }) }
  })
})
