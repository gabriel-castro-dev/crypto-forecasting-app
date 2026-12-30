# E-mails de login

Textos para colar no painel do Supabase, em **Authentication → Emails**. O repositório não os envia: eles só valem depois de salvos lá.

O nome do remetente fica em **Authentication → Emails → SMTP Settings** e só muda com um servidor de e-mail próprio.

## Confirm signup

Assunto: `Confirme seu e-mail no Investclaro`

```html
<h2>Confirme seu e-mail</h2>
<p>Alguém criou uma conta no Investclaro com este e-mail. Se foi você, confirme para entrar:</p>
<p><a href="{{ .ConfirmationURL }}">Confirmar e-mail</a></p>
<p>O link vale por 24 horas. Se não foi você, ignore esta mensagem.</p>
```

## Reset password

Assunto: `Crie uma senha nova no Investclaro`

```html
<h2>Crie uma senha nova</h2>
<p>Recebemos um pedido para trocar a senha da sua conta no Investclaro:</p>
<p><a href="{{ .ConfirmationURL }}">Escolher senha nova</a></p>
<p>Se não foi você, ignore esta mensagem. Sua senha continua a mesma.</p>
```

## Conferir no mesmo painel

- **URL Configuration:** o endereço do site e os retornos `/confirm` e `/reset-password`.
- **Sign In / Providers → Email:** a validade do link de 24 horas (86400 segundos), que é o que o site diz.
