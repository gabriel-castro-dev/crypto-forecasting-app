# Fase 5 — Ordem simulada e ordem preparada

ADR: 0011 · Etapas: plano, **design**, back-end, front-end, fechamento · Depende da Fase 3

## Objetivo

Praticar com dinheiro fictício e preparar uma ordem para executar na corretora, usando o mesmo fluxo que depois enviará ordens reais.

## Fluxo

1. A pessoa escolhe comprar ou vender em um ativo.
2. Informa quantidade ou valor, e tipo a mercado ou limitada.
3. Vê o resumo: total, custos estimados, peso na carteira e data do preço usado.
4. Confirma.
5. **Simulada:** aguarda a próxima abertura. **Preparada:** recebe os dados para digitar na corretora e depois marca se executou.

## Estados

`draft`, `confirmed`, `pending`, `filled`, `partially_filled`, `handed_off`, `cancelled`, `rejected`, `expired`, `unknown`.

Transição inválida é recusada no servidor. `partially_filled` e `unknown` já existem para as ordens reais, mas o executor simulado não os usa.

## Banco

| Tabela | Conteúdo |
|---|---|
| `orders` | dono, carteira, ativo, lado, tipo, quantidade, limite, executor, estado, chave de idempotência |
| `order_events` | histórico somente de acréscimo |
| `trading_limits` | limite por ordem e por dia, e chave geral de envio real, **desligada por padrão** |

- Escrita passa pela API, que valida regras e estado. A pessoa lê as próprias ordens por RLS, mas não altera a tabela diretamente.
- Chave de idempotência única por pessoa.

## Regras da simulação

- Saldo inicial escolhido pela pessoa.
- A mercado: abertura do pregão **seguinte** à confirmação. Limitada: só se o preço for alcançado depois dela.
- Nunca usar um preço que já era conhecido na hora da confirmação.
- Custos configuráveis, com padrão visível.
- Lote-padrão e fracionário tratados na B3; cripto aceita frações.
- Saldo ou quantidade insuficiente recusa a ordem.
- Provento e desdobramento valem também para a carteira simulada.
- Ordem limitada tem validade.

## Código

Interface `OrderExecutor` em `app/orders/`, com `SimulatedExecutor` e `PreparedExecutor`. Binance e conector local entram nas Fases 7 e 8 sem mudar o fluxo.

## Back-end entregue (30/12/2026)

- [x] Modelo de ameaças antes do código: `docs/seguranca/2026-12-30-ordens.md`.
- [x] Tabelas, funções, mapa de estados e permissões: `supabase/migrations/20261230160000_orders.sql`, depois de `20261230130000_portfolios.sql`.
- [x] `POST /orders/preview`, `POST /orders`, `GET /orders`, `GET /orders/{id}`, `POST /orders/{id}/cancel`, `/executed`, `/not_executed`.
- [x] `GET /simulations` e `PUT /simulations/{market}`: saldo livre, em ativos, resultado, posições, saldo inicial e custo.
- [x] Execução da simulada no fim dos jobs `b3-daily` e `daily`, com desdobramento, grupamento e bonificação deduzidos dos preços já coletados.
- [x] `/account` conta as ordens; exportação e exclusão as incluem.
- [x] Proventos pagos entram no saldo da simulada, conforme a quantidade na data-com, por `PayoutsService`.

### Decisões

| Decisão | Motivo |
|---|---|
| Quem executa é o job, não a abertura do app | o preço só chega com o job. Se a execução esperasse a pessoa voltar, um desdobramento no meio mudaria a escala do preço guardado, e um provento pago antes ficaria de fora |
| Preço de execução só entra por função exclusiva do job | o PostgREST é público, e a API não tem `service_role` |
| Vale a primeira sessão que **abre depois** da confirmação. Limitada ignora a sessão em andamento | a mínima do dia pode ter acontecido antes de a pessoa confirmar |
| Limitada executa no limite, ou na abertura, se ela já for melhor | é como uma oferta com limite funciona |
| Cancelar depois que uma sessão pode ter aberto vira pedido. A mercado, a API recusa | senão bastaria ver o preço e desistir |
| Compra que aguarda reserva saldo, e venda reserva unidades. A execução confere tudo de novo, com o preço real | a abertura pode vir acima da referência: a ordem termina em `rejected`, com `insufficient_balance` |
| Uma conta fictícia por mercado, em carteiras separadas | real e dólar não se somam |
| `GET /portfolios` devolve só as reais, e a simulada não aceita lançamento à mão | a simulada nunca entra em um total real, nem por descuido da tela |
| Custo padrão: 0,03% na B3 e 0,1% em cripto, sem corretagem | tabela abaixo |
| Saldo inicial padrão: R$ 10.000 e US$ 2.000, os valores dos mockups. Trava na primeira ordem | simular a primeira compra não pede um passo a mais |
| Limitada cai se o ativo desdobrar (`split`) | o limite foi escrito no preço antigo. O manual da B3 também encerra a oferta "válida até cancelar" quando há evento da empresa |
| Fração que sobra de grupamento é paga pelo preço do dia | sem isso, a pessoa perderia dinheiro fictício sem motivo |
| 150 ações são **duas** ordens na corretora: 100 no código normal e 50 no `F` (`broker_lots`, `lot_kind: "mixed"`) | o mercado fracionário vai de 1 a 99. O Design.md previa um código só |
| Executou menos que o preparado: `partially_filled`, e a ordem termina ali | o resto pode ser lançado à mão |
| Chave de idempotência no corpo, em `idempotency_key` | não muda a configuração de CORS |

| Fonte | O que sustenta |
|---|---|
| [B3, Manual de Procedimentos Operacionais de Negociação](https://www.b3.com.br/data/files/BB/E3/C9/1F/2EDFA9105B12E5A9AC094EA8/MPO%20de%20Negociacao%20da%20B3.pdf) | código `F` no fracionário; oferta válida até cancelar termina com evento da empresa |
| [B3, ação fracionada](https://borainvestir.b3.com.br/glossario/acao-fracionada/) e [B3, lote de BDR e ETF](https://www.b3.com.br/pt_br/noticias/alteracao-no-lote-padrao-de-bdrs-e-etfs.htm) | fracionário e lote de uma unidade em BDR e ETF. Para FII, lote de 1 é prática conhecida, sem fonte oficial achada |
| [C6 Bank, taxa de liquidação](https://www.c6bank.com.br/blog/taxa-de-liquidacao-b3) | 0,0300% para pessoa física (0,0050% + 0,0250%). Não achamos a linha na tabela da própria B3 |
| [Binance, taxas](https://www.binance.com/en/fee/schedule) | 0,1% no mercado à vista |
| [IETF, Idempotency-Key](https://www.ietf.org/archive/id/draft-ietf-httpapi-idempotency-key-header-09.html) | chave única por pedido; a mesma chave com outro conteúdo é recusada |

### Limites conhecidos

- O resultado da B3 aparece na manhã seguinte à abertura, de terça a sábado.
- O fracionário usa o preço do lote-padrão, que pode ser um pouco diferente.
- **"Já executei" com a data errada:** se a B3 já trouxe um negócio igual em outra data desde a confirmação, a API responde 409 com `code` = `possible_duplicate` e a data da linha. A pessoa usa essa data ou envia `is_another_trade`.
- **Desdobramento, grupamento e bonificação são deduzidos dos preços**, e não lidos de `asset_splits`: a simulação precisa desfazer a escala no dia em que a fonte a mudou, que pode não ser o da B3. O `b3-daily` faz isso (`app/market_data/splits.py`): a fonte passa a dividir os fechamentos antigos pelo mesmo número. Consequências:
  - só vale para mudança de ao menos 0,9% e para ativo com 3 pregões guardados;
  - a data pode ficar alguns dias fora se a coleta tiver parado; quantidade e preço continuam coerentes entre si;
  - cisão ou redução de capital que a fonte ajuste do mesmo jeito entra como desdobramento;
  - o que foi deduzido fica em `ingestion_runs.details`, relido por 30 dias. Se a rodada for morta entre gravar os preços e gravar esse registro, o evento se perde;
  - a carteira real não muda por essa dedução.
- Ativo cujo preço não puder ser lido adia só as carteiras que o têm.
- Falha da simulação em cripto fica só no log, para não parar as previsões; a ordem executa no dia seguinte, com o preço certo.
- Não há "recomeçar a simulação".
- `trading_limits` existe com o envio real desligado, e ninguém consegue ligar: a função para isso é da fase 7.

### Para o front-end

- Gerar `idempotency_key` ao abrir o resumo e repetir a mesma se o envio falhar.
- Os textos de `refusal` e de `detail` já vêm prontos. `reject_reason`: `insufficient_balance`, `insufficient_quantity`, `split`.
- `needs_answer` alimenta o próximo passo do Início. `can_cancel`, `can_mark_executed` e `cancel_requested` decidem os botões.
- "Informar em reais": mandar `amount` ao resumo e confirmar com a `quantity` que voltar.

## Front-end

- [x] Botões **Simular** e **Preparar ordem** na página do ativo.
- [x] Tela Ordens com histórico e estado em linguagem simples.
- [x] Selo "Simulado" sempre visível, com texto e não só cor.
- [x] Botão de confirmar bloqueado durante o envio.
- [x] Ordem pronta com o que copiar, "Já executei" e "Não executei".
- [x] Carteira simulada com saldo, posições e ajuste de saldo e custo.
- [x] Próximo passo do Início com a ordem que espera resposta. "Já executei" abre `/ordens/{id}/executada`, e a carteira se atualiza ao salvar.

### Onde está

| Parte | Arquivo em `web/app` |
|---|---|
| Telas | `pages/ordens/` (`index`, `nova`, `[id]/index`, `[id]/executada`) |
| Blocos | `components/order/`, `components/SimulatedTag.vue`, classe `ic-sim` |
| Textos e estados | `utils/orders.ts` |
| Leitura do formulário | `utils/order-form.ts`, `utils/executed-form.ts` |
| Resumo ao vivo e envio único | `composables/useOrderPreview.ts`, `composables/useOrderConfirm.ts` |

### Decisões do site (30/12/2026)

| Decisão | Motivo |
|---|---|
| Só dá para confirmar o resumo que está na tela: enquanto o novo não chega, o botão fica desligado | a pessoa confirma o que leu |
| Sem resposta ao confirmar, o formulário trava até reenviar o mesmo pedido | mudar a quantidade criaria outra chave e, talvez, uma segunda ordem |
| Ao confirmar, a tela da ordem troca a do formulário no histórico do navegador | "voltar" não reabre um resumo já confirmado |
| Compra em cripto abre em dólar | ninguém pensa em 0,0011 BTC |
| "Definir um limite" abre com o último preço | menos digitação; é um fato, não uma sugestão |
| Real e simulado em abas, com a lista simulada também tracejada | o mockup só marcava a carteira simulada, e uma linha "Executada" podia parecer real |

## Critérios de aceite

- [x] Dois envios com a mesma chave criam **uma** ordem (`test_same_key_makes_one_order_even_at_the_same_time`).
- [x] Teste prova que a simulação não usa preço passado (`tests/orders/test_simulation.py` e `test_the_database_refuses_a_price_known_before_the_confirmation`).
- [x] Carteira simulada nunca se mistura com a real em totais ou gráficos: a API só devolve as reais em `GET /portfolios`, e as telas de ordens separam as duas (`test/e2e/ordens.spec.ts`). O Início e a Carteira só leem `/portfolios`.
- [x] Ordem preparada não altera a carteira real sem a pessoa confirmar que executou.
- [x] `threat-modeling` do fluxo pronto, já pensando nas Fases 7 e 8.
