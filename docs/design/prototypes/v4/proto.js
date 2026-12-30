// Só para navegar no protótipo: tema, ocultar valores e opções de um grupo.
const T = localStorage.getItem('ic-tema') || new URLSearchParams(location.search).get('tema')
function tema(t) { document.documentElement.dataset.theme = t; document.querySelectorAll('.lg').forEach(x => x.src = x.dataset[t === 'dark' ? 'escuro' : 'claro']); document.querySelectorAll('[data-tema] span').forEach(x => x.textContent = t === 'dark' ? 'Tema claro' : 'Tema escuro') }
if (T) document.documentElement.dataset.theme = T
// Ocultar valores: vale em todas as telas. Reais e quantidades somem; porcentagens e preços de mercado ficam.
function ocultar(on) {
  document.querySelectorAll('[data-valor]').forEach(x => { x.dataset.v ??= x.textContent; x.textContent = on ? (/US\$/.test(x.dataset.v) ? 'US$\u00a0••••' : /R\$/.test(x.dataset.v) ? 'R$\u00a0••••' : '••••') : x.dataset.v })
  document.querySelectorAll('[data-oculta]').forEach(x => x.hidden = on); document.querySelectorAll('[data-oculta-msg]').forEach(x => x.hidden = !on)
  document.querySelectorAll('[data-ocultar]').forEach(x => { x.setAttribute('aria-pressed', on); x.classList.toggle('on', on) })
  // Ninguém confirma ordem sem ver o total: o botão primeiro mostra os valores.
  document.querySelectorAll('[data-resumo] .btn.full').forEach(x => { x.dataset.rotulo ??= x.textContent; if (on) { x.dataset.mostrar = ''; x.textContent = 'Mostrar valores' } else { delete x.dataset.mostrar; x.textContent = x.dataset.rotulo } })
}
addEventListener('DOMContentLoaded', () => {
  if (T) tema(T)
  if (new URLSearchParams(location.search).has('oculto') || localStorage.getItem('ic-oculto') === '1') ocultar(true)
  document.addEventListener('click', (e) => {
    if (e.target.closest('[data-tema]')) { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; localStorage.setItem('ic-tema', t); tema(t) }
    const b = e.target.closest('.seg button'); if (b) { [...b.parentNode.children].forEach(x => x.setAttribute('aria-pressed', x === b)); const g = b.closest('[data-troca]'); if (g && [...g.querySelectorAll('[data-op]')].some(x => x.dataset.op === b.textContent)) g.querySelectorAll('[data-op]').forEach(x => x.hidden = x.dataset.op !== b.textContent) }
    if (e.target.closest('[data-ocultar]')) { const on = localStorage.getItem('ic-oculto') !== '1'; localStorage.setItem('ic-oculto', on ? '1' : '0'); ocultar(on) }
    const m = e.target.closest('[data-mostrar]'); if (m) { e.preventDefault(); const r = m.closest('[data-resumo]'); r.querySelectorAll('[data-valor]').forEach(x => x.textContent = x.dataset.v); m.textContent = m.dataset.rotulo; m.removeAttribute('data-mostrar') }
  })
})
