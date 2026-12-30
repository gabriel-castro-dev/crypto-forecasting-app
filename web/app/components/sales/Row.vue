<script setup lang="ts">
import type { WealthClass } from '~/utils/asset-class'

/** Linha com quadradinho, nome e explicação à esquerda e um valor da pessoa à direita. Dentro de `<ul>`. */
const props = withDefaults(defineProps<{
  title: string
  /** `null` é "Não calculado", nunca zero. */
  value: number | null
  /** Resultado: sinal e cor de alta ou baixa. */
  signed?: boolean
  code: string
  assetClass?: WealthClass | null
}>(), { signed: false, assetClass: null })

const { hidden } = useHiddenValues()
/** Com "Ocultar valores", nem a cor conta se foi ganho ou prejuízo. */
const tone = computed(() => {
  if (!props.signed || hidden.value || !props.value) return ''
  return props.value > 0 ? 'text-rise' : 'text-fall'
})
</script>

<template>
  <TileRow
    :title="props.title"
    :code="props.code"
    :asset-class="props.assetClass"
  >
    <slot />
    <template #end>
      <div class="text-[1.0625rem] font-semibold max-md:max-w-[36vw]">
        <span
          v-if="props.value === null"
          class="text-base font-normal text-toned"
        >Não calculado</span>
        <MoneyValue
          v-else
          :class="tone"
          :value="props.value"
          :sign="props.signed"
          :decimals="2"
          personal
        />
      </div>
    </template>
  </TileRow>
</template>
