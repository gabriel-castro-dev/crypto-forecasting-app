<script setup lang="ts">
/** Aberta sem conta: o Google exige este endereço para o "Continuar com o Google". Mudou o que guardamos? Mude aqui. */
definePageMeta({ layout: 'public' })
useHead({ title: 'Privacidade' })

const sections = [
  { title: 'O que guardamos', items: [
    'Seu e-mail e, se você informar, seu nome.',
    'O que você lança ou importa: compras, vendas, proventos, renda fixa, fundos e ordens preparadas no app.',
    'Suas preferências, como tema e avisos.',
    'A senha é guardada pelo Supabase de forma embaralhada. Nós não conseguimos lê-la.',
  ] },
  { title: 'Se você entrar com o Google', items: [
    'O Google nos informa seu nome, seu e-mail e sua foto de perfil. Usamos só para criar a sua conta e reconhecer você.',
    'Não pedimos acesso a e-mails, contatos, arquivos nem a nada mais da sua conta Google.',
    'Não vendemos esses dados, não os usamos em anúncios nem para treinar inteligência artificial.',
  ] },
  { title: 'Planilhas e extratos', items: [
    'O app lê o arquivo, guarda as operações e descarta o arquivo.',
    'Não pedimos a senha da sua corretora nem do seu banco.',
  ] },
  { title: 'Quem processa os dados', items: [
    'Supabase: conta e carteira. Google Firebase: preferências e identificação da conta. Render: servidor do app. Vercel: site e contagem de visitas, sem cookies.',
    'Esses serviços podem registrar dados técnicos do acesso, como o endereço IP.',
    'Não vendemos nem compartilhamos seus dados com mais ninguém.',
  ] },
  { title: 'Quem consegue ver', items: [
    'Cada conta só abre os próprios dados, e o banco confere isso em cada consulta.',
    'Quem administra o projeto tem acesso técnico ao banco e só o usa para manter o app funcionando.',
  ] },
  { title: 'Baixar ou apagar', items: [
    'Em Perfil, você baixa tudo o que guardamos ou apaga a conta quando quiser.',
    'Apagar remove a conta, a carteira, as ordens e as preferências. Não dá para desfazer. Cópias de segurança dos serviços podem levar um tempo para expirar.',
  ] },
]
</script>

<template>
  <AppTextPage
    title="Privacidade"
    updated="31/12/2026"
    intro="O Investclaro é um projeto gratuito e de código aberto. Aqui está o que ele guarda sobre você, e para quê."
    :sections="sections"
  />
</template>
