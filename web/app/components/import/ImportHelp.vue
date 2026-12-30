<template>
  <!-- O caminho dos menus veio de um guia da B3 de 2022: conferir no site atual (Design.md, seção 11). -->
  <section>
    <h2 class="ic-h2 mb-3">
      Ainda não tem o arquivo?
    </h2>
    <ol class="grid gap-3.5 text-[0.9375rem] [counter-reset:passo] *:grid *:grid-cols-[28px_minmax(0,1fr)] *:gap-3 *:[counter-increment:passo] *:before:grid *:before:size-7 *:before:place-items-center *:before:rounded-full *:before:bg-surface-2 *:before:text-sm *:before:font-semibold *:before:content-[counter(passo)]">
      <li>
        <span>Entre na <a
          href="https://www.investidor.b3.com.br/"
          target="_blank"
          rel="noopener noreferrer"
          class="ic-link"
        >Área do Investidor da B3<span class="sr-only"> (abre em outra aba)</span></a> com CPF e senha.</span>
      </li>
      <li><span>Abra <b>Extratos</b> e depois <b>Movimentação</b>.</span></li>
      <li><span>Em <b>Filtrar</b>, escolha o maior período disponível.</span></li>
      <li><span>Use o botão de baixar, no canto inferior direito, e escolha <b>Excel</b>.</span></li>
    </ol>
    <p class="mt-4 text-[0.9375rem] text-toned">
      Se baixar <b>Posição</b>, também funciona, mas o rendimento só começa a ser contado hoje. Enviar os dois é o melhor: um traz a história, o outro confere as quantidades.
    </p>
  </section>
</template>
