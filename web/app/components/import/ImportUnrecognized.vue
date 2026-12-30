<script setup lang="ts">
import type { Unrecognized } from '~/types/portfolio'
import type { PickedAsset } from '~/utils/assets'
import { formatDay } from '~/utils/br-format'

/** Um código que não reconhecemos: qual é o ativo hoje? Não responder nunca impede o resto. */
const props = withDefaults(defineProps<{
  item: Unrecognized
  busy?: boolean
}>(), { busy: false })
const emit = defineEmits<{ answer: [symbol: string], later: [] }>()

const chosen = shallowRef<PickedAsset | null>(null)
watch(chosen, (asset) => {
  if (asset) emit('answer', asset.symbol)
})
</script>

<template>
  <AppNotice
    kind="next"
    icon="i-lucide-circle-question-mark"
    title="Um ativo precisa de você"
  >
    Não reconhecemos o código <b translate="no">{{ props.item.source_symbol }}</b>, com
    <PersonalText :parts="[{ units: props.item.quantity }]" /> {{ props.item.quantity === 1 ? 'unidade' : 'unidades' }} desde {{ formatDay(props.item.first_date) }}. Ele pode ter mudado de nome.
    <slot />
    <template #actions>
      <UButton
        v-if="props.item.suggested_symbol"
        color="neutral"
        variant="outline"
        :disabled="props.busy"
        :label="`É ${props.item.suggested_symbol}`"
        @click="emit('answer', props.item.suggested_symbol)"
      />
      <div class="w-full md:w-[300px]">
        <AssetPicker
          v-model="chosen"
          :disabled="props.busy"
          :label="`Código atual de ${props.item.source_symbol}`"
          placeholder="Código atual, como AXIA3"
        />
      </div>
      <UButton
        variant="ghost"
        :disabled="props.busy"
        label="Deixar para depois"
        @click="emit('later')"
      />
    </template>
  </AppNotice>
</template>
