# Roadmap

Direção (2026-12-28): **um copiloto de carteira que mostra o que você tem, o que mudou e quais cenários existem, e deixa você agir.** B3 é o modo principal, cripto é o segundo. App público, de código aberto e não comercial.

O nome do produto é **Investclaro**, escolhido em 30/12/2026. Nestes documentos ele aparece como "o app". A troca na interface acontece na fase 2.

Decisões em `docs/adr/` (0005 a 0012 são desta virada). Modo de trabalho em `docs/fases/README.md`: toda fase segue **plano, design, back-end, front-end**, nessa ordem.

## Fases

| Fase | Entrega | Depende de | Plano |
|---|---|---|---|
| 0 | Coleta religada e base corrigida | — | [fase 0](fases/2026-12-28-fase-0-base.md) |
| 1 | Dados da B3: ações, ETF, FII e BDR | 0 | [fase 1](fases/2026-12-28-fase-1-dados-b3.md) |
| 2 | Cara nova: barra lateral, claro/escuro, seletor Ações/Cripto, Início e página do ativo | 1 e o nome | [fase 2](fases/2026-12-28-fase-2-cara-nova.md) |
| 3 | Carteira: Excel da B3, CDI/Ibovespa, proventos e raio-X de risco | 1 e 2 | [fase 3](fases/2026-12-28-fase-3-carteira.md) |
| 4 | Previsão nova, sinais e placar do modelo | 1 e 2 | [fase 4](fases/2026-12-28-fase-4-previsao.md) |
| 5 | Ordem simulada e ordem preparada | 3 | [fase 5](fases/2026-12-28-fase-5-ordens-simuladas.md) |
| 6 | Tela de mudanças e ajuda de imposto | 3 | resumo abaixo |
| 7 | Cripto: carteira e ordens na Binance | 5 | resumo abaixo |
| 8 | Ordens reais na B3 pelo conector local | 5 e o teste do MT5 | resumo abaixo |
| 9 | Sentimento, "por que mexeu?", alertas e diário | 3 | resumo abaixo |
| 10 | MCP, renda fixa e outras corretoras | 7 | resumo abaixo |

Em paralelo com a Fase 1: [teste técnico do MT5](fases/2026-12-28-teste-mt5.md).

## Fases 6 a 10, em resumo

Cada uma ganha plano detalhado quando chegar perto.

### 6. Tela de mudanças e ajuda de imposto

- **Mudanças:** avisos sobre regras e impostos que afetam bolsa, renda fixa e cripto. A IA rascunha com link da **fonte oficial**, uma pessoa aprova, e só então publica. Cada aviso diz o que muda, para quem, a partir de quando e, se possível, se afeta a carteira da pessoa.
- **Primeiro aviso:** Lei 15.588/2026, que cobra 5% sobre LCI, LCA, CRI, CRA e LIG a partir de 2027. Títulos emitidos e integralizados até 31/12/2026 continuam isentos. Conferir o texto oficial antes de publicar.
- **Imposto:** acompanhar vendas do mês em relação ao limite de R$ 20 mil em ações, prejuízo a compensar e lembrete de prazo. **Gerar DARF fica fora**; o ReVar, da Receita, já faz isso.

### 7. Cripto: carteira e ordens na Binance

- Chave de API da pessoa, conforme o ADR-0010. Leitura primeiro, ordem depois, começando pelo ambiente de testes da Binance.
- Contratação da KVM 1 pelo IP fixo (ADR-0012).
- Avaliar depósito em reais por Pix pela API da Binance. A documentação só mostra um `orderId` na resposta, então precisa de teste antes de virar promessa.
- Revisão de segurança obrigatória antes de liberar ordens reais.

### 8. Ordens reais na B3

- Conector local conforme o ADR-0009. Só começa se o teste do MT5 passar.
- Na corretora, o app mostra os dados para Pix; a transferência é feita no banco da pessoa.
- Revisão de segurança obrigatória.

### 9. Sentimento, "por que mexeu?", alertas e diário

- **Sentimento** é um termômetro, não entra na previsão até provar ganho. Classificação por API de IA com modelo pequeno, comparada antes com o FinBERT-PT-BR em cerca de 300 textos rotulados à mão.
- **Fontes grátis primeiro:** documentos da CVM, manchetes com link e Bluesky. No teste de 28/12/2026, o Bluesky teve volume bom para "Ibovespa" e baixo por ação. **X** é pago por uso e fica para depois. **Reddit** está fora: segundo a imprensa especializada, parou de aceitar projetos novos em outubro de 2026.
- Mostrar sempre a quantidade de textos; com poucos, mostrar "dados insuficientes".
- **"Por que mexeu?"**: explicação da variação com as fontes citadas. Sem fonte, dizer que não há explicação clara.
- **Alertas** de preço, documento relevante, provento e mudança de sentimento.
- **Diário de decisões:** motivo da compra ou venda e como terminou.

### 10. MCP, renda fixa e outras corretoras

- **MCP** remoto para usar o app dentro de um agente de IA, com OAuth 2.1. Começa **só leitura**; no máximo prepara ordem, e a confirmação continua no app.
- **Renda fixa:** Tesouro Direto primeiro, por ter dados abertos.
- **Outras corretoras de cripto:** Mercado Bitcoin, Bybit, OKX, Coinbase e Foxbit.

## Entregue antes da virada

- Front-end v1 a v3 em Nuxt, com login e dashboard (agosto de 2026).
- ML v1 e iteração 2: escada de modelos, gate, métricas na API e Monte Carlo (ADR-0004).
- API FastAPI v1 e pipeline de coleta de cripto.
