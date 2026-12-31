<script setup lang="ts">
import type { Simulation } from '~/types/orders'
import { messageOf } from '~/utils/api-errors'
import { assetLabel } from '~/utils/asset-label'
import { currencyOf, formatDay, formatShare } from '~/utils/br-format'
import { decimalsOf, parseBrNumber, toInputNumber } from '~/utils/br-number'

/** Dinheiro fictício de um mercado: saldo, ativos e os ajustes da simulação. */
const props = defineProps<{
  account: Simulation
  /** O saldo inicial trava na primeira ordem. */
  hasOrders: boolean
}>()
const emit = defineEmits<{ changed: [] }>()

const api = useApi()
const positions = computed(() => props.account.positions.map(position => ({
  ...position,
  ...assetLabel({ market: props.account.market, symbol: position.symbol, name: position.name }),
})))
const currency = computed(() => currencyOf(props.account.currency))
const symbol = computed(() => (currency.value === 'BRL' ? 'R$' : 'US$'))

const editing = ref(false)
const balance = ref('')
const cost = ref('')
const errors = ref<{ balance?: string, cost?: string }>({})
const problem = ref<string | null>(null)
const saving = ref(false)

function open() {
  balance.value = toInputNumber(props.account.initial_balance, 2)
  cost.value = toInputNumber(props.account.cost_pct, 2)
  errors.value = {}
  problem.value = null
  editing.value = true
}

async function save() {
  if (saving.value) return
  const money = parseBrNumber(balance.value)
  const pct = parseBrNumber(cost.value)
  errors.value = {
    ...(!props.hasOrders && (money === null || money < 1 || money > 1_000_000_000) ? { balance: `Informe ao menos ${symbol.value} 1,00.` } : {}),
    ...(pct === null || pct > 10 ? { cost: 'Informe de 0 a 10%.' } : {}),
  }
  if (Object.keys(errors.value).length) return
  saving.value = true
  problem.value = null
  try {
    await api.put('/api/v1/simulations/{market}', {
      params: { path: { market: props.account.market } },
      body: { cost_pct: Number(pct!.toFixed(4)), ...(props.hasOrders ? {} : { initial_balance: Number(money!.toFixed(2)) }) },
    })
    editing.value = false
    emit('changed')
  } catch (error) {
    problem.value = messageOf(error)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section
    class="ic-sim px-[1.375rem] py-5"
    aria-label="Carteira simulada"
  >
    <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
      <SimulatedTag />
      <span class="text-[0.9375rem] text-toned">Dinheiro fictício, separado da sua carteira</span>
    </div>
    <dl class="grid grid-cols-2 gap-x-4 gap-y-3 md:grid-cols-3">
      <div>
        <dt class="ic-meta">
          Saldo livre
        </dt>
        <dd class="text-lg font-semibold">
          <MoneyValue
            :value="props.account.free_balance"
            :currency="currency"
            :decimals="2"
            personal
          />
        </dd>
      </div>
      <div>
        <dt class="ic-meta">
          Em ativos
        </dt>
        <dd class="text-lg font-semibold">
          <MoneyValue
            :value="props.account.invested_value"
            :currency="currency"
            :decimals="2"
            personal
          />
        </dd>
      </div>
      <div>
        <dt class="ic-meta">
          Resultado{{ props.account.start_date ? ` desde ${formatDay(props.account.start_date)}` : '' }}
        </dt>
        <dd class="text-lg font-semibold">
          <ChangeValue :value="props.account.result_pct" />
        </dd>
      </div>
    </dl>
    <p
      v-if="props.account.reserved_balance > 0"
      class="ic-meta mt-3"
    >
      <MoneyValue
        :value="props.account.reserved_balance"
        :currency="currency"
        :decimals="2"
        personal
      /> reservados para compras que aguardam o preço.
    </p>

    <ul
      v-if="positions.length"
      class="mt-4 border-t border-line"
      aria-label="Ativos na simulação"
    >
      <li
        v-for="position in positions"
        :key="position.symbol"
        class="grid grid-cols-[minmax(0,1fr)_auto] gap-3 border-b border-line py-2.5 last:border-b-0"
      >
        <span class="min-w-0">
          <span
            class="block font-semibold"
            translate="no"
          >{{ position.code }}</span>
          <span class="block truncate text-sm text-toned"><PersonalNumber
            :value="position.quantity"
            :decimals="decimalsOf(position.quantity)"
          /><template v-if="position.name"> · {{ position.name }}</template></span>
        </span>
        <span class="grid justify-items-end">
          <MoneyValue
            :value="position.value"
            :currency="currency"
            :decimals="2"
            personal
          />
          <ChangeValue
            class="text-sm"
            :value="position.result_pct"
          />
        </span>
      </li>
    </ul>

    <form
      v-if="editing"
      class="mt-4 grid max-w-[30rem] gap-4 border-t border-line pt-4"
      novalidate
      @submit.prevent="save"
    >
      <UFormField
        v-if="!props.hasOrders"
        label="Saldo inicial"
        :error="errors.balance"
        help="Com quanto você quer treinar. Não muda depois da primeira ordem simulada."
      >
        <UInput
          v-model="balance"
          inputmode="decimal"
          autocomplete="off"
          :disabled="saving"
          class="w-full"
          :ui="{ leading: 'pointer-events-none text-toned', base: 'ps-13' }"
        >
          <template #leading>
            {{ symbol }}
          </template>
        </UInput>
      </UFormField>
      <UFormField
        label="Custo por ordem, em %"
        :error="errors.cost"
        :help="`Vale para as próximas execuções. O padrão é ${formatShare(props.account.market === 'b3' ? 0.03 : 0.1, 2)}, sem corretagem.`"
      >
        <UInput
          v-model="cost"
          inputmode="decimal"
          autocomplete="off"
          :disabled="saving"
          class="w-full"
        />
      </UFormField>
      <AppNotice
        v-if="problem"
        kind="error"
        title="Não conseguimos salvar"
        :description="problem"
      />
      <div class="flex gap-3">
        <UButton
          type="submit"
          :loading="saving"
          :label="saving ? 'Salvando…' : 'Salvar'"
        />
        <UButton
          variant="ghost"
          :disabled="saving"
          label="Cancelar"
          @click="editing = false"
        />
      </div>
    </form>
    <UButton
      v-else
      variant="ghost"
      class="mt-2 -mb-2 -ml-2.5"
      :label="props.hasOrders ? 'Ajustar custo' : 'Ajustar saldo e custo'"
      @click="open"
    />
  </section>
</template>
