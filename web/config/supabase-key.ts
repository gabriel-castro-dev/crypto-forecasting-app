type Env = Record<string, string | undefined>

/**
 * Chave do Supabase que vai para o navegador. Só aceita chave pública: a secreta
 * ignora o RLS e daria a qualquer visitante acesso total ao banco.
 */
export function publicSupabaseKey(env: Env): string {
  const key = env.NUXT_PUBLIC_SUPABASE_KEY || env.SUPABASE_PUBLISHABLE_KEY || ''
  if (isSecret(key)) {
    throw new Error('A chave do Supabase do front é secreta. Use a publishable key (sb_publishable_...).')
  }
  return key
}

function isSecret(key: string): boolean {
  if (key.startsWith('sb_secret_')) return true
  const payload = key.split('.')[1] // chaves legadas são JWT com o papel no conteúdo
  if (!payload) return false
  try {
    return JSON.parse(Buffer.from(payload, 'base64url').toString()).role === 'service_role'
  }
  catch {
    return false
  }
}
