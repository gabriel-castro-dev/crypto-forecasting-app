import { useLocalStorage } from '@vueuse/core'
import { STORAGE_KEYS } from '~/utils/constants'

/** Estado de UI compartilhado entre layout e páginas (drawer de indicadores no mobile). */
export const useIndicatorsDrawer = () => useState<boolean>('cf-indicators-drawer', () => false)

/** Vela de alta vazada (padrão) ou preenchida; a conta guarda a escolha. */
export const useHollowCandles = () => useLocalStorage<boolean>(STORAGE_KEYS.hollowCandles, true)

/** Cenários do modelo (melhor/base/pior) visíveis depois da linha de corte. */
export const useScenarioPref = () => useLocalStorage<boolean>(STORAGE_KEYS.scenarios, true)

/** E-mail do cadastro recém-enviado (para a tela "Verifique seu e-mail"); só em memória. */
export const usePendingEmail = () => useState<string>('cf-pending-email', () => '')
