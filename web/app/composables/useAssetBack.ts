import { assetOrigin, backTarget } from '~/utils/nav'

/**
 * "Voltar" da página do ativo. Guarda de onde ela foi aberta, para a ida a Simular ou ao Placar
 * não apagar a origem. Vale enquanto o site estiver aberto.
 */
export function useAssetBack(path: string) {
  const origins = useState<Record<string, string | null>>('ic-asset-origins', () => ({}))
  const origin = assetOrigin(window.history.state?.back, origins.value[path])
  origins.value[path] = origin
  return backTarget(origin, '/descobrir')
}
