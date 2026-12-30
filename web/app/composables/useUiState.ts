/** E-mail do cadastro recém-enviado (para a tela "Verifique seu e-mail"); só em memória. */
export const usePendingEmail = () => useState<string>('cf-pending-email', () => '')
