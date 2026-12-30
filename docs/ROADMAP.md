# Roadmap

Direção (2026-12-28): **um copiloto de carteira que mostra o que você tem, o que mudou e quais cenários existem, e deixa você agir.** B3 é o modo principal, cripto é o segundo. App público, de código aberto e não comercial.

O nome do produto é **Investclaro**, escolhido em 30/12/2026. Nestes documentos ele aparece como "o app".

Decisões em `docs/adr/` (0005 a 0013 são desta virada). Modo de trabalho em `docs/fases/README.md`: toda fase segue **plano, design, back-end, front-end**, nessa ordem.

## Fases

| Fase | Entrega | Situação em 30/12/2026 | Plano |
|---|---|---|---|
| 0 | Coleta religada e base corrigida | pronta; fecha com três dias de coleta sem falha | [fase 0](fases/2026-12-28-fase-0-base.md) |
| 1 | Dados da B3: ações, ETF, FII e BDR | pronta; falta conferir saltos de preço em uma segunda fonte | [fase 1](fases/2026-12-28-fase-1-dados-b3.md) |
| 2 | Cara nova: barra lateral, claro/escuro, seletor Ações/Cripto, Início e página do ativo | pronta; falta teste com pessoas | [fase 2](fases/2026-12-28-fase-2-cara-nova.md) |
| 3 | Carteira: Excel da B3, CDI/Ibovespa, proventos e raio-X de risco | pronta; **falta validar com um arquivo real da B3** | [fase 3](fases/2026-12-28-fase-3-carteira.md) |
| 4 | Previsão nova, sinais e placar do modelo | pronta para a B3 com faixa histórica: nenhum modelo passou no gate; falta cripto | [fase 4](fases/2026-12-28-fase-4-previsao.md) |
| 5 | Ordem simulada e ordem preparada | pronta | [fase 5](fases/2026-12-28-fase-5-ordens-simuladas.md) |
| 6 | Tela de mudanças e ajuda de imposto | telas de mudanças e de vendas do mês prontas; **avisos aguardam aprovação**; falta a coleta semanal | [fase 6](fases/2026-12-30-fase-6-mudancas-e-imposto.md) |
| 7 | Cripto: carteira (7A) e ordens na Binance (7B) | plano pronto, **aguarda decisões do mantenedor**; a 7A não depende da VPS | [fase 7](fases/2026-12-30-fase-7-cripto-binance.md) |
| 8 | Ordens reais na B3 pelo conector local | a planejar; depende da 5 e do teste do MT5 | resumo abaixo |
| 9 | Notícias, "por que mexeu?", sentimento, alertas e diário | notícias prontas; sentimento depende de 300 textos rotulados; alertas e diário a planejar | [fase 9](fases/2026-12-30-fase-9-sentimento.md) |
| 10 | MCP, renda fixa e outras corretoras | a planejar; depende da 7 | resumo abaixo |

O que falta ligar, validar e decidir está no [handoff de 30/12](handoffs/2026-12-30.md).

As migrations `20261230*` precisam ser aplicadas no Supabase para as fases 1 a 6 e 9 funcionarem em produção.

Em paralelo com a Fase 1: [teste técnico do MT5](fases/2026-12-28-teste-mt5.md).

## Fases sem plano detalhado, em resumo

Cada uma ganha plano detalhado quando chegar perto.

### 8. Ordens reais na B3

- Conector local conforme o ADR-0009. Só começa se o teste do MT5 passar.
- Na corretora, o app mostra os dados para Pix; a transferência é feita no banco da pessoa.
- Revisão de segurança obrigatória.

### 9. Alertas e diário

Notícias e sentimento têm plano próprio (tabela acima, ADR-0013). Faltam planejar:

- **Alertas** de preço, documento relevante e provento.
- **Diário de decisões:** motivo da compra ou venda e como terminou.

### 10. MCP, renda fixa e outras corretoras

- **MCP** remoto para usar o app dentro de um agente de IA, com OAuth 2.1. Começa **só leitura**; no máximo prepara ordem, e a confirmação continua no app.
- **Renda fixa:** Tesouro Direto primeiro, por ter dados abertos.
- **Outras corretoras de cripto:** Mercado Bitcoin, Bybit, OKX, Coinbase e Foxbit.

## Entregue antes da virada

- Front-end v1 a v3 em Nuxt, com login e dashboard (agosto de 2026).
- ML v1 e iteração 2: escada de modelos, gate, métricas na API e Monte Carlo (ADR-0004).
- API FastAPI v1 e pipeline de coleta de cripto.
