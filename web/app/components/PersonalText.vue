<script setup lang="ts">
import type { TextPart } from '~/utils/text-parts'
import { decimalsOf } from '~/utils/br-number'

/** Frase com valores da pessoa: "Ocultar valores" esconde só os números dela. */
const props = defineProps<{ parts: readonly TextPart[] }>()
</script>

<template>
  <span><template
    v-for="(part, i) in props.parts"
    :key="i"
  ><template v-if="typeof part === 'string'">{{ part }}</template><MoneyValue
    v-else-if="'money' in part"
    :value="part.money"
    :sign="part.sign"
    :decimals="part.decimals ?? 2"
    personal
  /><PersonalNumber
    v-else
    :value="part.units"
    :decimals="decimalsOf(part.units)"
  /></template></span>
</template>
