<script setup lang="ts">
definePageMeta({ layout: 'public' })
useHead({ title: 'Termos de uso' })

const sections = [
  { title: 'O que o app faz', items: [
    'Mostra a sua carteira, notícias, simulações e estimativas para ajudar você a entender seus investimentos.',
    'As informações são gerais. A decisão de investir é sempre sua.',
  ] },
  { title: 'O que ele não garante', items: [
    'Preços podem atrasar ou vir errados, porque dependem de fontes públicas. Confira na sua corretora antes de decidir.',
    'Estimativas usam o passado e podem não se confirmar.',
    'O app é oferecido como está e pode ficar fora do ar, mudar ou terminar.',
  ] },
  { title: 'O que pedimos a você', items: [
    'Use dados seus e mantenha a sua senha em segredo.',
    'Não tente acessar dados de outras pessoas nem sobrecarregar o serviço.',
  ] },
  { title: 'Código aberto', items: [
    'O código está no GitHub, com licença MIT. Você pode ler, copiar e rodar a sua própria versão.',
  ] },
]
</script>

<template>
  <AppTextPage
    title="Termos de uso"
    updated="31/12/2026"
    intro="Ao usar o Investclaro, você concorda com o que está aqui."
    :sections="sections"
  />
</template>
