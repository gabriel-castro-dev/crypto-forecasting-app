<script setup lang="ts">
import type { Upcoming } from '~/types/portfolio'
import { upcomingRow } from '~/utils/home'

/** Vai cair na conta: os quatro proventos e vencimentos mais próximos. */
const props = defineProps<{ items: readonly Upcoming[] }>()
const rows = computed(() => props.items.slice(0, 4).map(item => upcomingRow(item)))
</script>

<template>
  <section aria-labelledby="vai-cair">
    <h2
      id="vai-cair"
      class="ic-h2-2"
    >
      Vai cair na conta
    </h2>
    <ul class="mt-3 grid gap-3 md:gap-2.5">
      <li
        v-for="row in rows"
        :key="row.id"
        class="grid grid-cols-[3.25rem_minmax(0,1fr)_auto] items-center gap-3"
      >
        <ClassTile
          :asset-class="row.assetClass"
          :date="row.date"
          code="Logo"
          size="sm"
        />
        <div class="min-w-0">
          <p class="leading-[1.25] font-semibold wrap-break-word">
            {{ row.title }}
          </p>
          <p class="text-sm text-toned">
            {{ row.date ? row.note : `${row.note}, sem data` }}
          </p>
        </div>
        <p class="text-right font-bold">
          <span
            v-if="row.isWorthToday"
            class="text-sm font-normal text-toned"
          >vale </span><MoneyValue
            :value="row.amount"
            personal
            :decimals="row.decimals"
          /><span
            v-if="row.isWorthToday"
            class="text-sm font-normal text-toned"
          > hoje</span>
        </p>
      </li>
    </ul>
  </section>
</template>
