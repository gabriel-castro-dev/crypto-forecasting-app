/** Para onde ir depois de entrar: só caminho deste site. `//outro.com` também começa com "/". */
export function safeReturnPath(target: string | null | undefined): string {
  return target && /^\/(?![/\\])/.test(target) && !/^\/(login|confirm)(?![\w-])/.test(target) ? target : '/'
}

export interface AuthHash {
  type: string | null
  error: string | null
  errorCode: string | null
}

/** Link de e-mail vencido e login do Google cancelado chegam ao mesmo endereço, com códigos diferentes. */
export function confirmFailure(hash: AuthHash): 'confirm-failed' | 'google-failed' {
  return hash.type || hash.errorCode?.startsWith('otp_') ? 'confirm-failed' : 'google-failed'
}
