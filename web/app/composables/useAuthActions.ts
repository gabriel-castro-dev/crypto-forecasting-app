/**
 * Ações de auth contra o Supabase com os textos do Design.md, seção 10.
 * Regra: nunca revelar se um e-mail existe; erros de credencial são sempre genéricos.
 */

export interface AuthResult {
  ok: boolean
  /** Mensagem genérica para exibir (quando ok=false) ou informativa (ok=true). */
  message?: string
  /** Dica discreta adicional (ex.: e-mail não confirmado) — nunca confirma existência. */
  hint?: string
}

export const AUTH_COPY = {
  invalidCredentials: 'E-mail ou senha inválidos',
  invalidCredentialsHint: 'Confira os dois e tente de novo.',
  unconfirmedHint: 'Se você acabou de se cadastrar, confirme o e-mail pelo link que enviamos.',
  loginNetwork: 'Não foi possível entrar agora. Tente de novo em alguns segundos.',
  signupFailed: 'Não foi possível criar a conta agora. Tente de novo.',
  resendSent: 'Se este e-mail for novo, enviamos outro link.',
  forgotSent: 'Se existir uma conta com este e-mail, o link chega em instantes.',
  forgotNetwork: 'Não foi possível enviar o link agora. Tente de novo.',
  passwordUpdated: 'Senha atualizada.',
  passwordUpdateFailed: 'Não foi possível salvar a senha nova. O link pode ter vencido: peça um novo.',
  sessionExpired: 'Sua sessão terminou. Entre de novo para voltar aonde estava.',
  linkExpired: 'Este link não vale mais. Peça um novo.',
  googleFailed: 'Não foi possível entrar com o Google. Tente de novo ou use seu e-mail.',
  emailConfirmed: 'E-mail confirmado.',
  accountDeleted: 'Sua conta foi apagada.',
} as const

function isNetworkError(error: { status?: number, message?: string } | null | undefined): boolean {
  if (!error) return false
  if (error.status === 0 || error.status === undefined) return /fetch|network|Failed to fetch/i.test(error.message ?? '')
  return error.status >= 500
}

export function useAuthActions() {
  const supabase = useSupabaseClient()

  const origin = () => (import.meta.client ? window.location.origin : '')

  async function signIn(email: string, password: string): Promise<AuthResult> {
    const { error } = await supabase.auth.signInWithPassword({ email: email.trim(), password })
    if (!error) return { ok: true }
    if (isNetworkError(error)) return { ok: false, message: AUTH_COPY.loginNetwork }
    const unconfirmed = /not confirmed/i.test(error.message ?? '')
    return { ok: false, message: AUTH_COPY.invalidCredentials, hint: unconfirmed ? AUTH_COPY.unconfirmedHint : AUTH_COPY.invalidCredentialsHint }
  }

  async function signUp(email: string, password: string): Promise<AuthResult> {
    const { error } = await supabase.auth.signUp({
      email: email.trim(),
      password,
      options: { emailRedirectTo: `${origin()}/confirm` },
    })
    // E-mail já existente: o Supabase devolve um usuário "fake" sem erro → mesma mensagem genérica.
    if (!error) return { ok: true }
    if (isNetworkError(error)) return { ok: false, message: AUTH_COPY.signupFailed }
    return { ok: false, message: AUTH_COPY.signupFailed, hint: error.message }
  }

  /** Entra ou cria a conta: o Google já confirmou o e-mail, então não enviamos link. */
  async function continueWithGoogle(): Promise<AuthResult> {
    const { error } = await supabase.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: `${origin()}/confirm` } })
    return error ? { ok: false, message: AUTH_COPY.googleFailed } : { ok: true }
  }

  async function resendConfirmation(email: string): Promise<AuthResult> {
    await supabase.auth.resend({ type: 'signup', email: email.trim(), options: { emailRedirectTo: `${origin()}/confirm` } })
    // Resposta idêntica exista ou não a conta.
    return { ok: true, message: AUTH_COPY.resendSent }
  }

  async function forgotPassword(email: string): Promise<AuthResult> {
    const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), { redirectTo: `${origin()}/reset-password` })
    if (error && isNetworkError(error)) return { ok: false, message: AUTH_COPY.forgotNetwork }
    return { ok: true, message: AUTH_COPY.forgotSent }
  }

  async function updatePassword(password: string): Promise<AuthResult> {
    const { error } = await supabase.auth.updateUser({ password })
    if (error) return { ok: false, message: AUTH_COPY.passwordUpdateFailed }
    return { ok: true, message: AUTH_COPY.passwordUpdated }
  }

  async function signOut(reason?: 'deleted'): Promise<void> {
    // A sessão some e o plugin account-guard apaga os dados da pessoa.
    await supabase.auth.signOut()
    await navigateTo({ path: '/login', query: reason && { reason } })
  }

  return { signIn, signUp, continueWithGoogle, resendConfirmation, forgotPassword, updatePassword, signOut }
}
