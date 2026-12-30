# Fase 4 — Previsão nova, sinais e placar

ADRs: 0004, 0007, 0008 · Etapas: plano, **design**, back-end, front-end, fechamento · Depende das Fases 1 e 2

## Objetivo

Trocar "vai a R$ 38,20" por "faixa provável de R$ 36 a R$ 40, risco alto, mais forte que o Ibovespa", e mostrar com que frequência isso acerta.

## O que prever

| Alvo | Baseline a vencer | Medida |
|---|---|---|
| Volatilidade futura | média móvel exponencial da volatilidade passada | QLIKE |
| Faixa do retorno (quantis 10, 50 e 90) | quantis históricos do próprio ativo | pinball loss e cobertura |
| Retorno relativo ao Ibovespa | zero, ou seja, igual ao índice | correlação de ranking por data |

Horizontes de 5, 21 e 63 sessões. Cripto usa os mesmos alvos, com Bitcoin no lugar do Ibovespa, em modelo separado.

## Regras de treino

- Alvos por **sessão do mercado**. `_build_symbol_frame` deixa de usar dias corridos.
- Embargo de pelo menos 63 sessões.
- Alvos sobrepostos não são amostras independentes; o erro estatístico precisa levar isso em conta.
- O universo é escolhido com dados de hoje, o que favorece quem sobreviveu. Registrar essa limitação e usar a lista de cada época quando houver.
- Período final reservado e aberto **uma vez** por ciclo de pesquisa. A rotina diária não escolhe modelo com ele.
- Candidatos: ridge, LightGBM e CatBoost. Todo teste vai para `docs/ml/experiments.md`, inclusive os que falharem.

## Gate

Publica por alvo e por horizonte, se todas forem verdade:

1. Ganho sobre a baseline acima da margem. Proposta inicial de 2%, a fixar **antes** de abrir o período final.
2. Ganho positivo em **todos** os folds.
3. Ganho confirmado no período final.
4. Para a faixa: cobertura entre 75% e 85%, já que ela promete 80%.

Sem aprovação, publica a **faixa histórica** com `is_fallback = true`. Força relativa reprovada não aparece.

## Sinais

| Sinal | Condição |
|---|---|
| Abaixo ou acima da faixa provável | preço atual fora da faixa publicada **antes** dele |
| Mais forte ou mais fraco que o Ibovespa | só com o modelo de força relativa aprovado |
| Risco subiu ou caiu | volatilidade prevista contra a média do próprio ativo |

Cada sinal traz motivo, data e horizonte. Nunca usa "compre", "venda", "oportunidade" ou "garantido".

## Placar

- Toda previsão vencida é comparada com o realizado: "a faixa acertou 78 de 100 vezes; o esperado era 80".
- Previsões antigas não são alteradas nem apagadas quando o modelo muda.
- Com poucos casos, mostra a quantidade em vez de uma porcentagem.

## API e telas

`GET /api/v1/assets/{market}/{symbol}/forecast`, `/signals` e `GET /api/v1/forecasts/scorecard`. A previsão entra na página do ativo; o placar tem página própria, com linguagem simples.

## Critérios de aceite

- Teste automático prova que nenhum dado posterior à data da previsão entra no treino.
- Mesma semente e mesmos dados geram o mesmo resultado.
- O treino completo cabe no limite de tempo do GitHub Actions.
- A tela distingue previsão de modelo e faixa histórica.
- O relatório final diz, sem rodeio, o que passou e o que não passou no gate.

## Estado (30/12/2026)

- [x] Pesquisa, protocolo e revisão do código atual: [2026-12-30-pesquisa-previsao-b3.md](../ml/2026-12-30-pesquisa-previsao-b3.md)
- [x] Treino e gate da B3: [experiments.md, B3-1](../ml/experiments.md)
- [x] Tabelas, jobs `b3-forecast` e `b3-evaluate`, workflow e as três rotas
- [ ] Aplicar `supabase/migrations/20261230120000_asset_forecasts.sql`. Até lá os jobs avisam e saem com 0, e as rotas respondem 503
- [x] Front-end: faixa por prazo, sinais e proventos na página do ativo, e `/placar`
- [ ] Cripto com os mesmos alvos, em modelo separado (não começado)

**O que passou no gate: nada.** Risco usa a média exponencial, a faixa é a histórica do próprio ativo (`is_fallback = true`) e a força relativa não aparece. O candidato mais próximo foi a faixa de 63 sessões: +4,3% e positivo nos seis folds, reprovado só pelo teste estatístico. O período final não foi aberto.

### Decisões do back-end

- **Quem decide o modelo é a pesquisa, não o job diário.** `app/ml/b3/cycle.yml` lista o que foi aprovado, e o job só treina isso. Hoje não treina nada e leva segundos. Se um modelo for aprovado, treina com todo o histórico a cada dia.
- **Gate com uma condição a mais:** teste de Diebold-Mariano para dados sobrepostos, com correção pelo número de candidatos.
- **Faixa em retorno com proventos.** O preço final do placar e dos sinais soma os proventos do período, então pode diferir do fechamento exibido na tela.
- **Preço fora da faixa** compara o fechamento com a faixa que **vencia naquele dia**. Por construção, acontece perto de 20% das vezes.
- **Risco subiu ou caiu:** volatilidade esperada para 21 sessões ao menos 25% acima ou abaixo da média do ativo em um ano. Um aviso por ativo.
- **Risco em palavras** usa os mesmos limites da fase 2 (25%, 40% e 60% ao ano), agora sobre a volatilidade esperada. `volatility` vem em pontos: `32.5` é 32,5% ao ano.
- **Placar:** cada linha traz `sessions`, os pregões distintos, e `is_conclusive`, a partir de 20. São 150 ativos por dia que andam juntos: 100 previsões vencidas cabem em um único pregão e ainda não provam nada. A tela deve usar `is_conclusive` em vez do corte de 100.
- **Previsão publicada não muda:** nem os jobs têm permissão de alterar ou apagar. Rodar duas vezes no dia não muda nada.
- **Espaço:** cerca de 110 mil linhas por ano, 35 MB. Sem retenção por enquanto.

### Decisões do front-end

- **Acerto também na faixa histórica.** O desenho o escondia, mas hoje todas as faixas são históricas, e o placar ficaria sem entrada. O texto separa os dois casos.
- **Cripto mostra 1, 3 e 7 dias**, vindos de `/forecasts`. A largura da faixa sai dos erros de todas as criptomoedas juntas, e a tela diz isso. Não há acerto, sinais nem força relativa.
- **Sinais somem** com 503 ou sem itens: a Faixa provável, da mesma migration, já avisa.
- **Oscilação por dia** nos sinais é a anual dividida pela raiz de 252.
- **Simular e Preparar ordem** aparecem sozinhos quando `/ordens/nova` existir (`components/asset/OrderActions.vue`), com `?market=&symbol=&modo=simular|preparar`.
