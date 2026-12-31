# E-mails de login

Modelos para colar no painel do Supabase, em **Authentication → Emails → Templates**, na aba **Source**. O repositório não os envia: eles só valem depois de salvos lá.

O nome do remetente fica em **Authentication → Emails → SMTP Settings** e só muda com um servidor de e-mail próprio.

## Confirm signup

Assunto: `Confirme seu e-mail no Investclaro`

Corpo: [emails/confirmar.html](emails/confirmar.html)

## Reset password

Assunto: `Crie uma senha nova no Investclaro`

Corpo: [emails/nova-senha.html](emails/nova-senha.html)

## Ao mudar os modelos

- O estilo fica em cada elemento, e o esqueleto é uma tabela: Gmail e Outlook ignoram boa parte do CSS comum.
- A coruja vem do site publicado, em PNG, porque o Gmail não mostra SVG. Sem a imagem, o e-mail continua legível.
- `{{ .ConfirmationURL }}` é trocado pelo Supabase. Não o edite.

## Conferir no mesmo painel

- **URL Configuration:** o endereço do site e os retornos `/confirm` e `/reset-password`.
- **Sign In / Providers → Email:** a validade do link de 24 horas (86400 segundos), que é o que o site diz.
