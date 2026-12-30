<script setup lang="ts">
/** Linha de `ic-panel` com nome e explicação à esquerda e um valor da pessoa à direita. */
const props = withDefaults(defineProps<{
  title: string
  /** `null` é "Não calculado", nunca zero. */
  value: number | null
  /** Resultado: sinal e cor de alta ou baixa. */
  signed?: boolean
}>(), { signed: false })

const { hidden } = useHiddenValues()
/** Com "Ocultar valores", nem a cor conta se foi ganho ou prejuízo. */
const tone = computed(() => {
  if (!props.signed || hidden.value || !props.value) return ''
  return props.value > 0 ? 'text-rise' : 'text-fall'
})
</script>

<template>
  <div class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 border-t border-line px-4 py-3.5 first:border-t-0 md:px-5">
    <div>
      <p class="font-semibold">
        {{ props.title }}
      </p>
      <p class="text-sm text-toned">
        <slot />
      </p>
    </div>
    <span
      v-if="props.value === null"
      class="text-[0.9375rem] text-toned"
    >Não calculado</span>
    <MoneyValue
      v-else
      class="font-semibold"
      :class="tone"
      :value="props.value"
      :sign="props.signed"
      :decimals="2"
      personal
    />
  </div>
</template>
