# ADR-0008 — Previsão de faixa, risco e força relativa, em vez de preço exato

Data: 2026-12-28 · Status: aceito · Altera o ADR-0004 (alvo, horizonte e gate)

## Contexto

O campeão em produção é o `drift`, com skill de +0,0020 contra o random walk. LightGBM (−0,0261) e GRU (−0,0079) perderam para ele, e o backtest rendeu −8,32%. O gate aceita `skill >= 0`, então um ganho indistinguível de ruído é publicado. Prever o preço exato de amanhã não entrega valor a quem investe no longo prazo.

## Decisão

- **Alvos novos:** volatilidade futura, quantis do retorno (faixa provável) e retorno relativo ao Ibovespa.
- **Horizontes em sessões:** 5, 21 e 63.
- **Modelos:** baselines simples, ridge e gradient boosting (LightGBM; CatBoost como candidato). GRU só volta se vencer nas mesmas condições.
- **Gate:** o modelo precisa vencer a baseline **com folga e em todos os folds**, e confirmar em um período final que não participou da escolha. A margem é fixada antes de abrir esse período.
- **Sem aprovação, o app mostra a faixa histórica**, com aviso de que não há previsão de modelo.
- **Placar público:** toda previsão publicada é comparada depois com o que aconteceu.
- **IA generativa não prevê preço.** Ela resume, explica e classifica texto.

## Alternativas descartadas

- LLM para prever preço, ou modelo de séries temporais pronto: em estudo de 2025 (arXiv 2511.18578), esses modelos prontos perderam para LightGBM e CatBoost em retorno diário de ações.
- Insistir em redes maiores: o problema é o alvo quase aleatório, não falta de capacidade.

## Consequências

- Continuam valendo do ADR-0004: modelo global, split por data com embargo, scaler só no treino, custos no backtest e rastreio por `model_version`.
- O embargo passa a cobrir 63 sessões, o que reduz a amostra útil.
- É possível que a força relativa não passe no gate. Nesse caso ela não aparece, e isso é um resultado aceitável.
