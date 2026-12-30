/**
 * Preferência de movimento (Design.md §7.3) fora do ciclo reativo — para
 * canvas, IntersectionObserver e diretivas, onde não há `setup()`.
 */
export function prefersReducedMotion(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

/** Curva de saída suave em JS (desenho progressivo em canvas/SVG). */
export function easeSection(t: number): number {
  const x = Math.min(1, Math.max(0, t))
  // Aproximação estável da curva CSS: forte no início, assíntota suave no fim.
  return 1 - (1 - x) ** 3
}
