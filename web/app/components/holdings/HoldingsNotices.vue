<script setup lang="ts">
import type { HoldingsView } from '~/composables/useHoldings'
import { needsAnswer } from '~/utils/funds'
import { SPLITS_SETTLED_KEY, splitId } from '~/utils/splits'
import type { TextPart } from '~/utils/text-parts'

/** Faixas junto do total: o que ficou fora dele e o que a pessoa pode resolver aqui. */
const props = defineProps<{ holdings: HoldingsView }>()
const emit = defineEmits<{ open: [key: string] }>()

const { rows, summary, missingFromTotal } = props.holdings
const { items: splitsSettled } = useDeviceList(SPLITS_SETTLED_KEY)

interface Line { key: string, parts: TextPart[], to?: string, open?: string, action?: string }

const lines = computed<Line[]>(() => {
  const list: Line[] = []
  if (missingFromTotal.value) list.push({ key: 'missing', parts: [missingFromTotal.value] })

  const unpriced = rows.value.filter(row => row.state === 'no_price')
  if (unpriced.length) {
    const one = unpriced.length === 1
    const names = one ? unpriced[0]!.title : `${unpriced.length} papéis`
    const applied = unpriced.reduce((sum, row) => sum + (row.invested ?? 0), 0)
    list.push({
      key: 'price',
      parts: [
        `${names} ainda não ${one ? 'tem' : 'têm'} preço. `,
        ...(applied ? ['Os ', { money: applied }, ' que você aplicou estão fora do total. '] : ['Por enquanto, fora do total. ']),
        'O preço chega na manhã depois do próximo pregão.',
      ],
    })
  }

  const issues = summary.value?.open_issues
  const unknown = issues?.unrecognized[0]
  const split = issues?.missing_splits?.find(item => !splitsSettled.value.includes(splitId(item)))
  const difference = issues?.differences[0]
  const fund = rows.value.find(row => row.source.kind === 'fund' && needsAnswer(row.source.fund))
  // Um de cada vez: o seguinte aparece quando este se resolve.
  if (unknown) list.push({ key: 'code', parts: [`Não reconhecemos o código ${unknown.source_symbol}.`], to: '/carteira/conferir', action: 'Resolver' })
  else if (split) list.push({ key: 'split', parts: [`O valor de ${split.symbol} pode estar errado.`], to: '/carteira/conferir', action: 'Conferir' })
  else if (difference) list.push({ key: 'units', parts: [`A quantidade de ${difference.symbol} não bate com a da B3.`], to: '/carteira/conferir', action: 'Conferir' })
  else if (fund) list.push({ key: 'fund', parts: [`Falta dizer qual é o fundo ${fund.title}.`], open: fund.key, action: 'Responder' })
  return list
})
</script>

<template>
  <ul
    v-if="lines.length"
    class="mt-3.5 grid max-w-[48.5rem] gap-2"
  >
    <li
      v-for="line in lines"
      :key="line.key"
      class="flex items-start gap-2.5 rounded-control bg-unread px-4 py-2.5"
    >
      <UIcon
        name="i-ph-warning-circle-bold"
        class="mt-px size-5 shrink-0"
        aria-hidden="true"
      />
      <p>
        <PersonalText :parts="line.parts" />
        <template v-if="line.action">
          {{ ' ' }}
          <NuxtLink
            v-if="line.to"
            :to="line.to"
            class="ic-link"
          >
            {{ line.action }}
          </NuxtLink>
          <button
            v-else
            type="button"
            class="ic-link"
            @click="emit('open', line.open!)"
          >
            {{ line.action }}
          </button>
        </template>
      </p>
    </li>
  </ul>
</template>
