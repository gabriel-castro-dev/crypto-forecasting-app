<script setup lang="ts">
/** Texto corrido em seções curtas: privacidade e termos. */
defineProps<{
  title: string
  updated: string
  intro: string
  sections: { title: string, items: string[] }[]
}>()

const REPOSITORY = 'https://github.com/gabriel-castro-dev/crypto-forecasting-app'
</script>

<template>
  <article class="grid gap-7">
    <div>
      <h1 class="text-[1.875rem] leading-[1.2] font-extrabold md:text-4xl">
        {{ title }}
      </h1>
      <p class="mt-3">
        {{ intro }}
      </p>
      <p class="mt-1 text-sm text-toned">
        Atualizado em {{ updated }}.
      </p>
    </div>
    <section
      v-for="section in sections"
      :key="section.title"
    >
      <h2 class="ic-h2-2 mb-2">
        {{ section.title }}
      </h2>
      <ul class="grid list-disc gap-1.5 pl-5">
        <li
          v-for="item in section.items"
          :key="item"
        >
          {{ item }}
        </li>
      </ul>
    </section>
    <section>
      <h2 class="ic-h2-2 mb-2">
        Fale com a gente
      </h2>
      <p>
        Dúvidas e pedidos: <a
          :href="`${REPOSITORY}/issues`"
          class="ic-link"
        >abra uma conversa no GitHub</a>. Ela é pública: não escreva dados pessoais. Para um assunto de segurança, use o <a
          :href="`${REPOSITORY}/security/advisories/new`"
          class="ic-link"
        >relato privado</a>.
      </p>
    </section>
    <AppLegalLinks />
  </article>
</template>
