<script setup lang="ts">
import { CLASS_LOOK, type WealthClass } from '~/utils/asset-class'
import { formatShare } from '~/utils/br-format'

/**
 * Bloco cheio com o subtotal de uma classe. É botão: `pressed` diz se a lista mostra só ela.
 * Em coluna estreita os valores ficam embaixo; na largura da tela do celular, em duas linhas.
 */
const props = withDefaults(defineProps<{
  assetClass: WealthClass
  value: number | null
  /** Ganho ou perda em reais. `null` some. */
  result?: number | null
  /** Peso no total, de 0 a 100. */
  weight?: number | null
  /** Ao lado do detalhe aberto: letra menor e sem "de resultado". */
  compact?: boolean
}>(), { result: null, weight: null, compact: false })

const pressed = defineModel<boolean>('pressed', { default: false })
</script>

<template>
  <button
    type="button"
    class="@container flex w-full rounded-panel text-left transition-[filter] duration-160 hover:brightness-[1.04]"
    :class="[CLASS_LOOK[props.assetClass].fill, pressed ? 'outline-3 outline-offset-2 outline-sun' : '']"
    :aria-pressed="pressed"
    @click="pressed = !pressed"
  >
    <span
      class="flex w-full flex-col justify-between gap-1 px-4 py-3 @max-[17rem]:min-h-28 @max-[17rem]:gap-1.5"
      :class="props.compact ? '@max-[17rem]:px-3.5' : '@max-[17rem]:px-[1.125rem]'"
    >
      <span class="flex items-baseline justify-between gap-2 text-xl leading-[1.2] font-bold @max-[17rem]:text-[1.3125rem]">
        {{ CLASS_LOOK[props.assetClass].plural }}
        <span
          v-if="props.weight != null"
          class="text-[1.0625rem] font-semibold"
        >{{ formatShare(props.weight) }}</span>
      </span>
      <span class="flex items-baseline justify-between gap-x-2 @max-[17rem]:block">
        <MoneyValue
          class="block text-xl leading-[1.15] font-bold"
          :class="props.compact ? '@max-[17rem]:text-[1.3125rem]' : '@max-[17rem]:text-2xl'"
          :value="props.value"
          personal
          :decimals="2"
        />
        <span
          v-if="props.result != null"
          class="block text-sm leading-[1.3]"
        >
          <MoneyValue
            :value="props.result"
            personal
            sign
            :decimals="2"
          /><span :class="props.compact ? 'sr-only' : '@min-[17rem]:sr-only'"> de resultado</span>
        </span>
      </span>
    </span>
  </button>
</template>
