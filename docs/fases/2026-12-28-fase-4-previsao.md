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
