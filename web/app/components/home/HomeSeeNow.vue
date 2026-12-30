<script setup lang="ts">
import type { SeeNowItem } from '~/composables/useSeeNow'
import type { TextPart } from '~/utils/text-parts'

/** "Para ver agora": até três itens, dois no celular. Só o primeiro botão da lista é o principal. */
const props = defineProps<{ items: readonly SeeNowItem[] }>()

/** "Cerca de R$ 8.690": estimativa sem centavos. */
const rounded = (parts: readonly TextPart[]) => parts.map(part => (typeof part === 'object' && 'money' in part ? { ...part, decimals: Math.abs(part.money) < 100 ? 2 : 0 } : part))
const notices = computed(() => props.items.map(({ notice }) => (notice.kind === 'maturity' ? { ...notice, detail: rounded(notice.detail) } : notice)))
const firstWithAction = computed(() => props.items.findIndex(item => item.actions.length))
</script>

<template>
  <section aria-labelledby="para-ver-agora">
    <h2
      id="para-ver-agora"
      class="ic-h2"
    >
      Para ver agora
    </h2>
    <ul class="mt-3">
      <NoticeItem
        v-for="(item, i) in props.items"
        :key="item.notice.key"
        :notice="notices[i]!"
        look="now"
      >
        <template
          v-if="item.actions.length"
          #actions
        >
          <UButton
            v-for="(action, j) in item.actions"
            :key="action.label"
            :color="i === firstWithAction && !j ? 'primary' : 'neutral'"
            :variant="i === firstWithAction && !j ? 'solid' : 'outline'"
            :label="action.label"
            :to="action.to"
            @click="action.onClick"
          />
        </template>
      </NoticeItem>
    </ul>
  </section>
</template>
