<script setup lang="ts">
import { RadioGroupItem, RadioGroupRoot } from 'reka-ui'
import type { FundOption } from '~/types/portfolio'
import { formatCnpj, fundTitle } from '~/utils/funds'

/**
 * "Qual destes é o seu fundo?" Na conferência, escolher já responde e vai junto ao salvar; com
 * `confirm`, a resposta só vai no botão.
 */
const props = withDefaults(defineProps<{
  fundName: string
  options: readonly FundOption[]
  busy?: boolean
  problem?: string | null
  confirm?: boolean
}>(), { busy: false, problem: null, confirm: false })
const emit = defineEmits<{ answer: [cnpj: string | null] }>()

const NONE = 'nenhum'
const chosen = ref<string>()
function choose(value: string) {
  chosen.value = value
  if (!props.confirm) emit('answer', value === NONE ? null : value)
}
const choices = computed(() => [
  ...props.options.map(option => ({ value: option.cnpj, title: fundTitle(option.name), detail: [`CNPJ ${formatCnpj(option.cnpj)}`, option.fund_class].filter(Boolean).join('. ') })),
  { value: NONE, title: 'Nenhum destes', detail: 'Fica com o valor do extrato' },
])
</script>

<template>
  <section :class="props.confirm ? '' : 'rounded-panel bg-unread p-4 md:px-[1.375rem] md:py-5'">
    <h2 :class="props.confirm ? 'ic-h3' : 'ic-h2'">
      Qual destes é o seu fundo?
    </h2>
    <p class="mt-1 max-w-[60ch] text-toned">
      No extrato ele aparece como <b
        class="text-default"
        translate="no"
      >{{ props.fundName }}</b>. A resposta liga o fundo à cota que a CVM publica todo dia.
    </p>
    <RadioGroupRoot
      :model-value="chosen"
      :aria-label="`Qual é o fundo ${props.fundName}`"
      :disabled="props.busy"
      class="mt-3.5 grid gap-2"
      @update:model-value="choose($event as string)"
    >
      <RadioGroupItem
        v-for="choice in choices"
        :key="choice.value"
        :value="choice.value"
        class="group flex min-h-14 items-center gap-3 rounded-control bg-surface px-3.5 py-2 text-left leading-[1.35] transition-colors duration-160 data-[state=checked]:bg-sun data-[state=checked]:text-on-sun"
      >
        <span
          class="grid size-[1.375rem] shrink-0 place-items-center rounded-full border-2 border-strong group-data-[state=checked]:border-current"
          aria-hidden="true"
        >
          <span class="size-2.5 rounded-full bg-current opacity-0 group-data-[state=checked]:opacity-100" />
        </span>
        <span class="min-w-0">
          <b class="block font-semibold wrap-anywhere">{{ choice.title }}</b>
          <span class="block text-sm">{{ choice.detail }}</span>
        </span>
      </RadioGroupItem>
    </RadioGroupRoot>
    <p
      v-if="props.problem"
      class="mt-2 text-sm text-fall"
      role="alert"
    >
      {{ props.problem }}
    </p>
    <UButton
      v-if="props.confirm && chosen && chosen !== NONE"
      class="mt-3"
      :loading="props.busy"
      :label="props.busy ? 'Salvando…' : 'É este'"
      @click="emit('answer', chosen)"
    />
    <slot />
  </section>
</template>
