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

## Front-end

- Botões **Simular** e **Preparar ordem** na página do ativo.
- Tela Ordens com histórico e estado em linguagem simples.
- Selo "Simulado" sempre visível, com texto e não só cor.
- Botão de confirmar bloqueado durante o envio.

## Critérios de aceite

- Dois envios com a mesma chave criam **uma** ordem.
- Teste prova que a simulação não usa preço passado.
- Carteira simulada nunca se mistura com a real em totais ou gráficos.
- Ordem preparada não altera a carteira real sem a pessoa confirmar que executou.
- `threat-modeling` do fluxo pronto, já pensando nas Fases 7 e 8.
