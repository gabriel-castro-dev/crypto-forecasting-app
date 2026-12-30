import type { Market } from '~/types/api'
import { assetLabel } from './asset-label'

/**
 * Menu do app: esta é a única lista. A barra lateral e a barra inferior leem daqui.
 *
 * Tela nova entra aqui no mesmo PR que cria a rota, nesta ordem (Design.md, seção 3):
 * Início, Carteira, Descobrir, Ordens. Nada de "em breve".
 */
export interface NavItem {
  label: string
  to: string
  icon: string
  /** O mesmo ícone, cheio: item da tela aberta. */
  activeIcon: string
  /** Outras rotas que mantêm o item marcado. */
  also?: readonly string[]
}

export const MAIN_NAV: readonly NavItem[] = [
  { label: 'Início', to: '/', icon: 'i-ph-house-bold', activeIcon: 'i-ph-house-fill' },
  { label: 'Carteira', to: '/carteira', icon: 'i-ph-wallet-bold', activeIcon: 'i-ph-wallet-fill' },
  { label: 'Descobrir', to: '/descobrir', icon: 'i-ph-compass-bold', activeIcon: 'i-ph-compass-fill', also: ['/ativo', '/placar'] },
  { label: 'Ordens', to: '/ordens', icon: 'i-ph-receipt-bold', activeIcon: 'i-ph-receipt-fill' },
]

/** Só na barra lateral e só com aviso publicado; no celular, a entrada é uma linha no Perfil. */
export const CHANGES_NAV: NavItem = { label: 'Mudanças', to: '/mudancas', icon: 'i-ph-scales-bold', activeIcon: 'i-ph-scales-fill' }

export function sidebarNav(publishedChanges: number): readonly NavItem[] {
  return publishedChanges ? [...MAIN_NAV, CHANGES_NAV] : MAIN_NAV
}

/** Fica no rodapé da barra lateral, com o nome da pessoa, e no fim da barra inferior. */
export const PROFILE_NAV: NavItem = { label: 'Perfil', to: '/perfil', icon: 'i-ph-user-bold', activeIcon: 'i-ph-user-fill' }

const isUnder = (path: string, base: string) => path === base || path.startsWith(`${base}/`)

export function isNavActive(item: NavItem, path: string): boolean {
  if (item.to === '/') return path === '/'
  return [item.to, ...(item.also ?? [])].some(base => isUnder(path, base))
}

/** Para onde o "Voltar" leva: a tela do menu de onde a pessoa veio ou, sem ela, `fallback`. */
export function backTarget(previous: string | null | undefined, fallback: string): { label: string, to: string } {
  const path = previous?.split(/[?#]/)[0]
  const origin = path ? MAIN_NAV.find(item => item.to === path) : undefined
  if (origin && previous) return { label: origin.label, to: previous }
  return { label: MAIN_NAV.find(item => item.to === fallback)?.label ?? 'Voltar', to: fallback }
}

/** Telas abertas pela página do ativo, e que voltam para ela. */
const OPENED_FROM_ASSET = ['/ordens/nova', '/placar']

/** De onde a página do ativo foi aberta. Voltando de Simular ou do Placar, vale a origem de antes. */
export function assetOrigin(previous: string | null | undefined, remembered: string | null | undefined): string | null {
  const path = previous?.split(/[?#]/)[0]
  return (path && OPENED_FROM_ASSET.includes(path) ? remembered : previous) ?? null
}

/** Placar e Nova ordem são abertos pela página de um ativo, então "Voltar" leva a ela. */
export function assetBackTarget(previous: string | null | undefined, fallback = '/descobrir'): { label: string, to: string } {
  const [, market, symbol] = previous?.match(/^\/ativo\/(b3|crypto)\/([A-Za-z0-9]+)/) ?? []
  if (!previous || !market || !symbol) return backTarget(previous, fallback)
  return { label: assetLabel({ market: market as Market, symbol: symbol.toUpperCase() }).code, to: previous }
}
