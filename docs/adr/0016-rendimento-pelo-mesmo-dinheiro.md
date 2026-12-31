# ADR-0016 — Rendimento em reais, comparado com o mesmo dinheiro nos mesmos dias

Data: 2026-12-31 · Status: aceito · Substitui, no site, a rentabilidade ponderada pelo tempo de `/performance`

## Contexto

Havia duas contas para "rendi mais que o CDI?". O Início aplica no CDI o que a pessoa colocou e tirou, nos mesmos dias. A aba Desempenho encadeava o retorno de cada dia, só da bolsa. Com carteiras inventadas, as duas discordaram em 12% a 21% dos casos ([medida e fontes](../fases/2026-12-31-desempenho-e-risco.md#2-por-que-não-usar-o-cálculo-atual)).

## Decisão

1. O rendimento é em **reais**: valor no fim, menos o do começo, menos o que entrou, mais o que saiu, mais os proventos pagos.
2. CDI e Ibovespa recebem e perdem **o mesmo dinheiro, nos mesmos dias**.
3. A porcentagem é o rendimento sobre o **dinheiro que esteve aplicado, em média** (Dietz modificado). A base é a mesma nas três linhas, então a ordem em reais e em porcentagem é sempre igual. Nunca ao ano.
4. Dinheiro de **valor parado** sai da comparação no dia em que parou. Falta de dado não vira "perdeu do CDI".
5. Uma função só calcula o período. Início e Desempenho leem dela.

O encadeamento diário continua por dentro, só para achar a maior queda.

## Alternativas descartadas

- **Retorno ponderado pelo tempo:** julga o gestor, não o dinheiro da pessoa. Um mês com R$ 500 pesa igual a um com R$ 50 mil.
- **Taxa interna de retorno:** pode não existir ou ter mais de uma resposta, e é difícil de explicar em uma frase.
- **Mostrar os dois métodos:** dois números para a mesma pergunta.

## Consequências

- A porcentagem pode diferir da rentabilidade da corretora. A ajuda ao lado dela diz isso.
- Tudo é antes do imposto, dos dois lados.
- Papel sem taxa que já foi resgatado com ganho conta em "rendeu" e não no CDI. Na maioria dos casos a taxa sai do próprio resgate (ADR-0014).
