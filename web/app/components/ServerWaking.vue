<script setup lang="ts">
/** A API gratuita desliga sozinha e leva até 1 minuto para ligar (Design.md, seção 9). */
const { waking, seconds } = useServerWaking()
</script>

<template>
  <section
    v-if="waking"
    class="ic-panel mb-7 max-w-[640px] p-5"
    aria-labelledby="ligando-servidor"
  >
    <div role="status">
      <h2
        id="ligando-servidor"
        class="ic-h2"
      >
        Ligando o servidor
      </h2>
      <p class="mt-1.5 text-toned">
        Ele desliga quando ninguém usa, para o app continuar gratuito. Leva até 1 minuto. A tela abre sozinha.
      </p>
    </div>
    <div
      role="progressbar"
      aria-label="Tempo de espera"
      aria-valuemin="0"
      aria-valuemax="60"
      :aria-valuenow="Math.min(seconds, 60)"
      class="mt-4 h-1.5 overflow-hidden rounded-full bg-surface-2"
    >
      <div
        class="h-full origin-left rounded-full bg-primary transition-transform duration-160"
        :style="{ transform: `scaleX(${Math.min(seconds / 60, 1)})` }"
      />
    </div>
    <p class="ic-meta mt-2">
      {{ seconds }} segundos
    </p>
  </section>
</template>
