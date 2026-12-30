<script setup lang="ts">
import type { SessionNumbers } from '~/types/news'

/** As maiores altas e baixas em duas listas, onde a linha do dia não cabe. */
const props = defineProps<{ numbers: SessionNumbers }>()

const lists = computed(() => [
  { title: 'Subiram mais', items: props.numbers.gainers },
  { title: 'Caíram mais', items: props.numbers.losers },
].filter(list => list.items.length))
</script>

<template>
  <div class="grid grid-cols-2 gap-3">
    <div
      v-for="list in lists"
      :key="list.title"
    >
      <h3 class="text-base font-semibold">
        {{ list.title }}
      </h3>
      <ul>
        <li
          v-for="(item, i) in list.items"
          :key="item.symbol"
          :class="i > 2 ? 'max-md:hidden' : ''"
        >
          <NewsMover
            row
            :symbol="item.symbol"
            :asset-class="item.asset_class"
            :pct="item.change_pct"
          />
        </li>
      </ul>
    </div>
  </div>
</template>
