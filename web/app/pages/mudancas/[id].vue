<script setup lang="ts">
import { ruleChanges } from '#build/mudancas'
import { newsTopicRoute } from '~/utils/news-topics'
import { boldParts, CHANGES_OPENED_KEY, fullDate, noticeVersion, ruleChangeImpact, ruleChangeSections } from '~/utils/rule-changes'

/** Um aviso: isso me afeta? O que faço? */
const route = useRoute('mudancas-id')
const change = ruleChanges.find(item => item.id === route.params.id)
const title = change?.title ?? 'Não encontramos este aviso'

// A carteira é só apoio: o aviso abre sem esperar por ela, e sem ela o bloco não aparece.
const portfolio = usePortfolioSummary()
const fixedIncome = usePortfolioFixedIncome()
const impact = computed(() => (change
  ? ruleChangeImpact(change, { positions: portfolio.data.value?.summary?.positions ?? [], papers: fixedIncome.data.value?.papers })
  : null))
const sections = computed(() => (change ? ruleChangeSections(change, { withNote: !impact.value?.mayAffect && !impact.value?.spared.length }) : []))

const opened = useDeviceList(CHANGES_OPENED_KEY)
onMounted(() => {
  if (change) opened.add(noticeVersion(change))
})

useHead({ title })
</script>

<template>
  <div>
    <ScreenHeader
      :title="title"
      bar-title="Mudança"
      :back="{ label: 'Regras e impostos', to: '/noticias?assunto=regras' }"
    />

    <article
      v-if="change"
      class="grid max-w-[42.5rem] gap-[1.625rem]"
    >
      <div class="-mt-2 md:-mt-4">
        <ChangesEffectiveBadge :change="change" />
        <p
          v-if="change.correction"
          class="mt-3 max-w-[62ch] text-toned"
        >
          Corrigido em {{ fullDate(change.correction.date) }}: {{ change.correction.text }}
        </p>
      </div>

      <ChangesChangeImpact
        v-if="impact?.mayAffect"
        :symbols="impact.symbols"
        :papers="impact.papers"
        :note="change.affects.note"
      />
      <ChangesNotAffected
        v-else-if="impact?.spared.length"
        :papers="impact.spared"
      />

      <section
        v-for="section in sections"
        :key="section.title"
      >
        <h2 class="ic-h2-2 mb-1.5">
          {{ section.title }}
        </h2>
        <p class="max-w-[62ch]">
          <component
            :is="part.bold ? 'strong' : 'span'"
            v-for="(part, i) in boldParts(section.text)"
            :key="i"
          >
            {{ part.text }}
          </component>
        </p>
      </section>

      <section>
        <h2 class="ic-h2-2 mb-1.5">
          Fonte oficial
        </h2>
        <ul class="grid justify-items-start">
          <li
            v-for="source in change.sources"
            :key="source.url"
          >
            <a
              :href="source.url"
              target="_blank"
              rel="noopener noreferrer"
              class="ic-link inline-flex min-h-11 items-center gap-1.5 md:min-h-8"
            >
              {{ source.label }}
              <UIcon
                name="i-ph-arrow-square-out-bold"
                class="size-4 shrink-0"
                aria-hidden="true"
              />
              <span class="sr-only">abre em outra aba</span>
            </a>
          </li>
        </ul>
        <p class="ic-meta mt-2">
          Conferido em {{ fullDate(change.checked_on) }}.
        </p>
      </section>
    </article>

    <template v-else>
      <p class="mb-5 max-w-[60ch] text-toned">
        O endereço pode estar incompleto. Veja a lista ou confira o link que você recebeu.
      </p>
      <UButton
        :to="newsTopicRoute('regras')"
        label="Ver as mudanças"
      />
    </template>
  </div>
</template>
