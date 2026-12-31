<script setup lang="ts">
import { NuxtLink } from '#components'
import { noticeDay, noticeLink, noticeTile, type Notice } from '~/utils/notifications'

/**
 * Um aviso, com o quadradinho na cor da classe. Vai dentro de `<ul>`.
 * `now`: em "Para ver agora", com texto e botões no slot `actions`.
 * `short`: no sino, só o título, porque o texto já está no Início.
 * `full`: no sino, com texto e dia; notícia mostra o nome do jornal.
 */
const props = withDefaults(defineProps<{
  notice: Notice
  look?: 'now' | 'short' | 'full'
}>(), { look: 'full' })

const emit = defineEmits<{ open: [] }>()

const tile = computed(() => noticeTile(props.notice))
const link = computed(() => (props.look === 'now' ? null : noticeLink(props.notice)))
const linkProps = computed(() => {
  if (!link.value) return {}
  return link.value.external ? { to: link.value.to, target: '_blank', rel: 'noopener noreferrer' } : { to: link.value.to }
})
const SIZE = { now: 'md', short: 'bell-short', full: 'bell' } as const
</script>

<template>
  <li>
    <component
      :is="link ? NuxtLink : 'div'"
      v-bind="linkProps"
      class="grid rounded-control"
      :class="[
        props.look === 'now' ? 'grid-cols-[3.875rem_minmax(0,1fr)] gap-3.5 py-3.5' : 'grid-cols-[3.875rem_minmax(0,1fr)_auto] gap-3 px-2.5',
        props.look === 'short' ? 'items-center py-[0.4375rem]' : '',
        props.look === 'full' ? 'py-[0.5625rem]' : '',
        props.look !== 'now' && !props.notice.is_read ? 'bg-unread' : '',
        link ? '-outline-offset-3! transition-colors duration-160 hover:bg-surface-2' : '',
      ]"
      @click="emit('open')"
    >
      <ClassTile
        :asset-class="tile.assetClass"
        :date="tile.date"
        :code="tile.code"
        :size="SIZE[props.look]"
      />
      <div>
        <h3
          class="leading-[1.25]"
          :class="[
            props.look === 'now' ? 'text-[1.09375rem] font-semibold' : 'text-base',
            props.look !== 'now' && (props.notice.is_read ? 'font-medium' : 'font-semibold'),
          ]"
        >
          <span
            v-if="props.look !== 'now' && !props.notice.is_read"
            class="sr-only"
          >Não lido: </span>{{ props.notice.title }}
        </h3>
        <p
          v-if="props.look !== 'short' && (props.notice.source_name || props.notice.detail.length)"
          class="leading-[1.35] text-pretty text-toned"
          :class="props.look === 'now' ? 'mt-0.5' : 'text-sm'"
        >
          <template v-if="props.notice.source_name">
            {{ props.notice.source_name }}<span class="sr-only">, abre em outra aba</span>
          </template>
          <PersonalText
            v-else
            :parts="props.notice.detail"
          />
        </p>
        <div
          v-if="$slots.actions"
          class="mt-2.5 flex flex-wrap gap-2"
        >
          <slot name="actions" />
        </div>
      </div>
      <UIcon
        v-if="props.look === 'short'"
        name="i-ph-caret-right-bold"
        class="size-[1.125rem]"
        aria-hidden="true"
      />
      <time
        v-else-if="props.look === 'full'"
        class="text-sm leading-[1.4] text-toned"
        :datetime="props.notice.date"
      >{{ noticeDay(props.notice.date) }}</time>
    </component>
  </li>
</template>
