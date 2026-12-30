# Log de experimentos — ML/Forecasting (marco 3)

Registro corrido das rodadas de experimento: configuração, seed, métricas e a decisão tomada.
Convenção: uma seção por experimento, id `EXP-{n}`; métricas sempre com skill score vs naive
(ver ADR-0004). Nada aqui é normativo — o que vale em produção é `app/ml/config/ml.yml`
e o `model_version` gravado em `model_metrics`.

## Decisões de setup (Fase 0 — 2026-08-23)

- Dependências do grupo `ml`: `torch 2.13.0+cpu` (índice pytorch-cpu), `lightgbm`, `scikit-learn 1.9`.
- `vectorbt` ficou **fora** do lock por ora: risco de incompatibilidade com o `pandas>=3.0`
  do projeto. Tentar na Fase 5 (backtest exploratório); se não resolver com pandas 3,
  a análise exploratória usa o motor próprio (`app/ml/backtest/engine.py`), que é o
  componente versionado de qualquer forma.
- Embargo entre splits fixado em 7 dias = max(horizons); invariante validada no loader
  (`app.ml.config.MLConfig`).

## Decisões de fechamento (Fase 8 — 2026-08-23)

- Backtest executa a posição no **close do sinal** (não há open de t+1 no dataset diário);
  o gap até a primeira execução real é modelado pelo `slippage_pct`. Documentado em
  `app/ml/backtest/engine.py`.
- Banda de incerteza = quantis 10/90% dos resíduos de validação do campeão, com largura
  forçada a não diminuir com o horizonte (cummin/cummax).
- Monitoramento recupera o close de origem da própria linha publicada
  (`origin = predicted_close × exp(−predicted_log_return)`) — sem consulta extra.
- Produção grava cada rodada em `model_metrics` (validação) e o job semanal preenche
  `realized_metrics`; este arquivo fica para experimentos manuais (tuning, novas features).

## Revisão de código (2026-08-23)

- Walk-forward de produção passou de holdout único para **4 folds** contíguos de 45 dias
  (expanding-window); candidatos, gate e bandas usam o pool dos folds e o skill por fold
  vai para `model_metrics.metrics.per_fold_skill_h1`.
- Linha de fallback em `model_metrics` grava as métricas do naive (o publicado), com o
  campeão reprovado e o ranking em `hyperparams`.
- Removidos: serialização do scaler (ADR-0004 não armazena artefatos), registry de
  baselines, split treino/val/teste fixo (só walk-forward), `get_model_metrics` sem uso.
- `predictions.horizon_days` restrito a 1–7 (migration `20260823230000`).
- O comando `backtest` anexa relatórios `BT-{data}` abaixo.

## Revisão Codex no PR #20 (2026-08-26)

- **Vela aberta (P1, confirmado no banco: 20 velas com `close_time > now()`):** a coleta
  diária às 00:05 UTC guarda a vela do dia corrente com minutos de negociação. Agora
  `build_dataset(..., as_of=run_date)` e `score_predictions(..., as_of=now)` descartam
  velas com `close_time > as_of` — origem da previsão, targets e realizações usam só
  velas fechadas. Efeito prático: a origem passa a ser a vela de ontem (fechada), e o
  h=1 volta a ser um dia de verdade.
- **Colisão de índices na inferência da GRU (P1):** origens vêm de `build_dataset` e o
  histórico da GRU de `finalize_training_frame` — RangeIndex distintos que colidem.
  `GRUModel.predict` agora carrega a identidade da linha pedida em coluna própria
  (`_requested`/`_origin`) com `ignore_index`, e exige índice único. Não havia
  disparado porque o campeão real é o drift.
- **Carteira equal-weight em log (P2):** média de log-retornos é a média geométrica;
  o motor agora agrega retornos simples por dia e volta a log só para o acumulado.
  Os relatórios `BT-*` anteriores a esta data subestimam levemente ROI/Sharpe.

## Iteração 2 — Fase 0: rodada vigente sai do run local (2026-08-26)

- **Causa da primeira falha no Actions** (run 33003574807, 39 s): `python -m app.ml.main`
  chama `setup_logging()` → `get_settings()`, e o `Settings` monolítico exige
  `BINANCE_API_KEY`/`SECRET` mesmo em um job que só fala com o Supabase. Os jobs
  `ml-forecast`/`ml-evaluate` eram os únicos criados sem essas variáveis. Primeiro
  contorno: passar os secrets aos dois jobs no workflow (foi o que rodou a evidência
  abaixo). A revisão de padrões apontou que isso viola a regra do AGENTS.md ("env vars
  só são exigidas quando um componente conecta de fato"), então a causa-raiz foi
  corrigida: `BINANCE_API_KEY`/`SECRET` viraram opcionais no `Settings` e o
  `BinanceClient` falha com mensagem clara na conexão se faltarem; o contorno saiu do
  workflow. Vale a partir da próxima imagem `crypto-ml` publicada de `main`.
- **Evidência** (run [33003779118](https://github.com/gabriel-castro-dev/crypto-forecasting-app/actions/runs/33003779118),
  5 min 6 s, `workflow_dispatch` a partir do branch com a correção; imagem `crypto-ml`
  de `main`): `model_version = 20260826-7eb4400-drift`, `git_sha` real, 112 linhas
  (16 símbolos × 7 horizontes), gate liberado (skill h1 +0,0020 — igual ao run local),
  20 velas abertas ignoradas. Ranking mantido: drift > ridge > gru > gbm.
- **Vela aberta refletida no banco:** última vela fechada de `klines_1d` = 2026-08-25,
  `target_time` de h=1 = 2026-08-26 → origem = ontem, como previsto na revisão do PR #20.
- **Pendente (fora do controle deste branch):** (a) confirmar o cron das 00:05 UTC de
  27/08 (`gh run list --workflow crypto_jobs.yml`); (b) `ml-evaluate` manual — o
  `workflow_dispatch` foi negado pela sessão; os runs de 23/08 e 24/08 já têm ≥ 20
  alvos realizados, e o cron de segunda 02:00 UTC preenche `realized_metrics` de
  qualquer forma. Nenhum dos dois bloqueia as fases seguintes.

## Iteração 2 — Fases 1 e 2: métricas na API e `model_type` na curva (2026-08-26)

- `GET /api/v1/forecasts/metrics` devolve `ForecastMetricsOut` construído **do mesmo
  registro que o job grava** (`build_metrics_record` → JSON → `from_record`); o teste
  `tests/ml/test_forecast_metrics_schema.py` quebra se gravação e leitura driftarem.
  Renomeação só na borda: `mae` → `mae_log_return`, `baseline_mae` →
  `baseline_mae_log_return`; `gate` sobe de `hyperparams` para o topo; `n` vira `int`
  (o jsonb guarda `173.0` porque `_jsonable` converte tudo em float — não mexi na gravação).
- **Confiança** = `round(dir_acc × 100)` em h=1; `null` com `n < 120` (`MIN_CONFIDENCE_SAMPLES`
  = `dataset.min_history_days`, com teste que impede os dois de divergirem). Na rodada
  vigente isso deixa `PLUMEUSDT` (n=38) sem confiança e 3 ativos com previsão sem entrada
  em `per_symbol` (não estavam na validação) — o front mostra `—`, como combinado.
  Leitura honesta: as acurácias direcionais ficam entre 43 % e 58 %, i.e., ao redor do
  acaso; a coluna informa o que o modelo sabe, não promete acerto.
- `model_type` entrou em `ForecastOut` sem migration: uma consulta extra a
  `model_metrics` por request (um run = uma `model_version`); `null` se a linha faltar.
- OpenAPI exportado e `openapi.d.ts` regenerado; front `lint/typecheck/test` verdes.
- Ficou para depois: `n` gravado como int na origem (mudaria o jsonb das rodadas antigas);
  `realized_metrics` continua `null` até o `ml-evaluate` rodar.

## Iteração 2 — Fase 3: Monte Carlo fase 1 (2026-08-26)

- **Simulação no job** (`app/ml/montecarlo.py`): cada trajetória reamostra **uma linha
  inteira de validação** (resíduos de h=1..7 da mesma origem) sobre o drift previsto —
  preserva a forma de trajetórias reais em vez de sortear um erro i.i.d. por passo, e a
  marginal por horizonte continua sendo a distribuição empírica dos resíduos, então os
  quantis 10/90 da nuvem reproduzem `pred_lower/pred_upper` por construção (teste
  `test_cloud_agrees_with_uncertainty_band`, tolerância de 25 % da largura da banda em log).
  Seed = CRC32 de `model_version:símbolo` (a revisão apontou que uma seed só por versão
  deixava as nuvens de ativos diferentes correlacionadas índice a índice); 1000 trajetórias/símbolo (`montecarlo.n_paths`);
  preços arredondados a 6 algarismos significativos (~80 KB por linha em jsonb).
- **Correção colateral:** a banda do fallback usava os quantis de resíduo do **campeão
  reprovado**; agora usa os do naive (`ŷ = 0`), que é o modelo publicado. Sem isso a
  nuvem do fallback (resíduos do naive) e a banda não fechariam.
- **Persistência:** `monte_carlo_runs` (unique `symbol, model_version`; índice
  `(symbol, run_at desc)` cobre a FK e a leitura da API; RLS + `authenticated_select`).
  Migration aplicada via MCP; advisors: só o aviso pré-existente de leaked-password do
  Auth e "índice ainda não usado" (tabela recém-criada). Sem retenção por ora — ~1,3 MB/dia;
  se pesar, apagar versões antigas ou mover para Storage com ponteiro.
- **API:** `GET /api/v1/forecasts/monte-carlo?symbol=` devolve `MonteCarloSeries` em
  camelCase (`alias_generator=to_camel`), `observed` = últimas 60 velas **fechadas** de
  `klines_1d` (`drop_open_candles`, oldest-first, segundos UTC); 404 sem nuvem do ativo.
- **Pendente:** a tabela só recebe dados quando a imagem `crypto-ml` for republicada a
  partir de `main` (o job do Actions roda a imagem de `main`); até o merge o endpoint
  responde 404 em produção. Não rodei `train-predict` local para não voltar a `git_sha=local`.
- **Fase 2 do roadmap (fora):** resíduos condicionados ao regime e `realized` no endpoint.

## Experimentos

_(rodadas de produção ficam em `model_metrics`; registrar aqui experimentos manuais e os
relatórios `BT-*` do comando `backtest`)_

<!-- Template:
## EXP-1 — {descrição curta}
- Data: · Fase: · Seed:
- Config: {hiperparâmetros ou diff vs ml.yml}
- Validação (por horizonte h1/h4/h7): MAE ret · dir-acc · skill score
- Por símbolo (piores 3):
- Decisão: {segue / descarta / vira campeão}
-->

## BT-20260824 — backtest do campeão `drift` (validação)
- Data: 2026-08-24 · Treino: 2021-05-13 → 2026-08-17
- Ranking (skill h1 vs naive): drift +0.0020, ridge -0.0045, gru -0.0079, gbm -0.0261
- Skill h1 por fold: +0.0037, -0.0023, +0.0028, +0.0033
- Gate: Skill score 0.0020 em y_1 — publicação liberada.
- Estratégia long/flat: ROI -8.32% · Sharpe -0.77 · max drawdown -16.84% · 10 trades
- Buy-and-hold: ROI -3.08% · Sharpe 0.10 · max drawdown -27.77%

## CR-1 — GRU fora e bibliotecas no lugar de código próprio (2026-12-30)

Só cripto. Alvo, gate, tabelas e API não mudaram.

**Dados:** velas diárias públicas de `data-api.binance.vision` dos 20 ativos de `symbols.yml`, 1.825 dias, com as features do próprio repositório. `bid_ask_spread` e `order_imbalance` não existem aí; em produção elas já são descartadas por falta de dados. Configuração de `ml.yml`: 4 folds de 45 dias, embargo de 7.

### A GRU ajuda?

Skill em h=1 contra o naive. As três datas têm janelas de validação que não se sobrepõem.

| Rodada | Semente | GRU por fold | GRU | Campeão com GRU | Campeão sem GRU |
|---|---|---|---|---|---|
| 2026-12-30 | 42 (produção) | −0,0074 · +0,0019 · +0,0171 · +0,0144 | +0,0072 | `ridge+gru` +0,0102 | `ridge` +0,0097 |
| 2026-12-30 | 1 | +0,0010 · +0,0050 · +0,0084 · +0,0206 | +0,0092 | `ridge+gru` +0,0111 | `ridge` +0,0097 |
| 2026-12-30 | 2 | +0,0055 · +0,0084 · −0,0106 · −0,0013 | +0,0008 | `ridge` +0,0097 | `ridge` +0,0097 |
| 2026-07-03 | 42 | −0,0127 · +0,0068 · −0,0116 · −0,0105 | −0,0075 | `drift` +0,0014 | `drift` +0,0014 |
| 2026-01-04 | 42 | +0,0066 · +0,0002 · −0,0051 · −0,0151 | −0,0029 | `drift` −0,0009 | `drift` −0,0009 |

**Ela já foi publicada.** Os logs do Actions mostram `ensemble:gru+drift` em 28/12/2026 (skill +0,0059). Em 29 e 30/12 o campeão foi o `ridge`, e de 02 a 08/10 foi o `drift`. Logs anteriores a outubro já expiraram.

**Decisão: remover.** A GRU não ajuda de forma consistente:

- Com a semente de produção, foi positiva em 6 de 12 folds e perdeu do naive em dois dos três semestres.
- Trocar só a semente leva o skill de +0,0092 a +0,0008 e inverte o sinal de folds.
- No melhor caso, o ensemble com ela ganha 0,0014 sobre o `ridge` sozinho, diferença menor que a variação entre sementes.

**O que muda:** em rodadas como a de 28/12 o campeão passa a ser `ridge`, `drift` ou a média dos dois. Custo: numa semente entre três ela foi positiva nos quatro folds, então pode haver algum sinal recente que deixamos de usar.

### O que foi trocado

| Antes | Agora |
|---|---|
| `splits.py` | `TimeSeriesSplit` sobre o calendário |
| `FeatureScaler`, chamado à mão em cada fold e na inferência | `Pipeline` com `StandardScaler` e `FunctionTransformer(np.clip)` |
| MAE e RMSE próprios | `sklearn.metrics` |
| um Ridge por horizonte | um `Ridge` com todos os alvos |
| `fit(frame, features, alvos)` | `fit(X, y)`, para caber no `Pipeline` |

O Ridge único é possível porque `finalize_training_frame` já descarta linhas com qualquer horizonte sem alvo.

**Mantidos:** acerto de direção, skill, laço do walk-forward, gate e seleção, pelos motivos do [parecer](2026-12-30-pesquisa-previsao-b3.md). O ensemble também fica: `ridge` e `drift` superam o naive juntos desde setembro.

### Conferência

- `tests/ml/test_characterization.py` compara métricas, campeão e previsões com números gravados pelo código antigo. Tolerância relativa de 1e-9, conferida no Windows e na imagem Linux.
- Nos dados reais, código antigo sem GRU contra o novo, em 2026-12-30 (campeão `ridge`) e 2026-10-24 (campeão `ridge+drift`): mesma escolha e maior diferença relativa de 2,3e-11.
- **Trajetória `base` do Monte Carlo:** pode apontar para outra trajetória (5 de 18 ativos em 2026-12-30, com 50 trajetórias). Com número par de trajetórias, duas ficam à mesma distância da mediana, e o arredondamento desempata. As trajetórias são as mesmas.
- **Coluna constante a menos de arredondamento:** o scaler antigo ampliava esse ruído até desvio 1; o `StandardScaler` a zera. Só apareceu em dado sintético.

**Imagem `crypto-ml`:** de 581 MB para 344 MB comprimida (−41%) e de 2,65 GB para 1,5 GB em disco.

## B3-1 — ciclo de pesquisa da fase 4 (2026-12-30)

Protocolo, candidatos e margens fixados antes em [2026-12-30-pesquisa-previsao-b3.md](2026-12-30-pesquisa-previsao-b3.md). Dados: Yahoo, 150 ativos do `b3_universe` (95 ações, 30 FIIs, 18 BDRs, 7 ETFs), 04/01/2016 a 28/12/2026. Semente 42, 4 threads.

**Resultado: nenhum modelo passou no gate.** O app publica a média exponencial (risco) e a faixa histórica, com `is_fallback = true`; a força relativa não aparece. **O período final não foi aberto**: só seria aberto para quem passasse nos folds, então continua disponível para o próximo ciclo.

### Folds de desenvolvimento

Seis folds de 252 sessões, de 24/05/2019 a 23/06/2025. Reprova por ganho abaixo da margem (M), algum fold não positivo (F) ou falta de significância (S).

**Volatilidade (ganho em QLIKE sobre a média exponencial)**

| Sessões | Candidato | Ganho | Por fold | p | Reprova |
|---|---|---|---|---|---|
| 5 | `har` | −3,9% | −33,6% · +8,7% · +2,2% · −2,1% · +5,1% · +8,3% | 0,7047 | MFS |
| 5 | `blend` | +4,9% | −1,2% · +10,1% · +6,1% · +3,6% · +6,3% · +6,9% | 0,0034 | F |
| 5 | `lightgbm` | −7,7% | −38,9% · +9,9% · +6,4% · −12,9% · −5,3% · +8,1% | 0,7901 | MFS |
| 5 | `catboost` | −12,8% | −80,7% · +10,9% · +6,8% · +2,5% · +4,7% · +8,6% | 0,7624 | MFS |
| 21 | `har` | −7,0% | +0,4% · −25,7% · −22,7% · −27,4% · −20,2% · +7,8% | 0,7916 | MFS |
| 21 | `blend` | +10,3% | +10,7% · +26,1% · +5,2% · −0,3% · +1,2% · +12,3% | 0,0313 | FS |
| 21 | `lightgbm` | −18,1% | −22,9% · +20,6% · −0,2% · −50,8% · −38,2% · −4,0% | 0,9165 | MFS |
| 21 | `catboost` | −7,8% | −15,2% · +20,9% · +1,6% · −3,8% · −5,6% · −8,1% | 0,8058 | MFS |
| 63 | `har` | −13,7% | +32,2% · −457,8% · −32,5% · −44,1% · −141,0% · +5,3% | 0,6395 | MFS |
| 63 | `blend` | +19,8% | +22,9% · +29,1% · +18,2% · −0,6% · −24,9% · +23,6% | 0,0747 | FS |
| 63 | `lightgbm` | −5,0% | +17,1% · +25,7% · −53,1% · −35,2% · −278,5% · −26,1% | 0,6379 | MFS |
| 63 | `catboost` | −0,2% | +16,7% · +25,9% · −36,6% · +9,5% · −243,4% · −21,7% | 0,5073 | MFS |

**Faixa (ganho em pinball sobre os quantis históricos)**

| Sessões | Candidato | Ganho | Por fold | p | Cobertura | Reprova |
|---|---|---|---|---|---|---|
| 5 | `scaled` | +1,3% | +3,5% · +0,8% · −0,6% · +0,7% · +1,7% · +1,1% | 0,0443 | 78,6% | MFS |
| 5 | `blend` | +2,1% | +6,5% · +0,8% · −0,2% · +1,0% · +1,7% · +1,0% | 0,0613 | 79,1% | FS |
| 5 | `lightgbm` | −0,7% | +2,6% · −0,8% · −1,3% · −1,5% · −2,9% · −2,3% | 0,6957 | 81,0% | MFS |
| 5 | `catboost` | −1,8% | +1,1% · −1,2% · −2,1% · −1,1% · −3,2% · −6,4% | 0,9239 | 78,8% | MFS |
| 21 | `scaled` | +1,1% | +1,7% · +0,5% · −1,3% · +2,7% · +1,3% · +1,4% | 0,1292 | 79,2% | MFS |
| 21 | `blend` | +2,1% | +4,0% · +0,9% · −0,1% · +3,3% · +1,6% · +1,7% | 0,0324 | 79,5% | FS |
| 21 | `lightgbm` | −5,1% | +0,9% · −8,2% · −5,6% · −2,6% · −8,5% · −11,8% | 0,9971 | 79,8% | MFS |
| 21 | `catboost` | −7,3% | +1,9% · −9,2% · −8,5% · −2,5% · −9,3% · −24,9% | 0,9849 | 78,4% | MFS |
| 63 | `scaled` | +2,9% | +2,5% · +4,9% · +0,4% · +8,2% · −1,3% · +1,9% | 0,0791 | 80,6% | FS |
| 63 | `blend` | +4,3% | +5,2% · +4,6% · +1,6% · +8,8% · +0,7% · +3,0% | 0,0186 | 80,5% | S |
| 63 | `lightgbm` | −10,9% | −2,9% · −50,1% · +0,9% · +0,0% · −18,6% · −7,6% | 0,9964 | 78,6% | MFS |
| 63 | `catboost` | −15,4% | −0,9% · −47,8% · +0,2% · −3,5% · −39,2% · −25,1% | 0,9996 | 75,6% | MFS |

**Força relativa (correlação de ranking média por data)**

| Sessões | Candidato | Ganho | Por fold | p | Reprova |
|---|---|---|---|---|---|
| 5 | `ridge` | +0,026 | +0,054 · +0,014 · −0,006 · +0,002 · +0,071 · +0,020 | 0,0354 | FS |
| 5 | `lightgbm` | +0,025 | +0,036 · +0,004 · +0,051 · −0,014 · +0,045 · +0,028 | 0,0051 | F |
| 5 | `catboost` | +0,031 | +0,041 · +0,006 · +0,058 · −0,005 · +0,056 · +0,031 | 0,0014 | F |
| 21 | `ridge` | +0,037 | +0,130 · +0,017 · −0,068 · −0,002 · +0,109 · +0,039 | 0,0996 | FS |
| 21 | `lightgbm` | +0,036 | +0,041 · −0,002 · +0,047 · −0,024 · +0,089 · +0,066 | 0,0317 | FS |
| 21 | `catboost` | +0,055 | +0,025 · −0,002 · +0,097 · −0,008 · +0,133 · +0,086 | 0,0018 | F |
| 63 | `ridge` | +0,070 | +0,176 · −0,003 · −0,072 · +0,012 · +0,213 · +0,094 | 0,0648 | FS |
| 63 | `lightgbm` | +0,037 | +0,028 · −0,000 · +0,025 · −0,019 · +0,071 · +0,116 | 0,0897 | FS |
| 63 | `catboost` | +0,040 | +0,033 · +0,010 · +0,106 · −0,036 · −0,001 · +0,128 | 0,0625 | FS |

A faixa histórica, que é o que vai ao ar, cobriu 80,3%, 79,2% e 77,2% dos casos em 5, 21 e 63 sessões, para uma promessa de 80%.

### Leitura

- **Volatilidade.** Modelos sozinhos perdem da média exponencial: carregam o nível de 2020 para os anos calmos. O `blend` ganha 4,9%, 10,3% e 19,8%, mas não em todos os folds: −1,3% no fold da crise (5 sessões) e −24,9% no de 2023/24 (63 sessões).
- **Faixa.** Boosting quantílico perde em quase todos os casos, e piora com o horizonte. O `blend` fica acima de 2% nos três horizontes. Em **63 sessões foi quem chegou mais perto**: +4,3%, positivo nos seis folds, cobertura de 80,5%. Cumpre as condições dos folds do plano original e reprova só no teste estatístico que acrescentei antes de treinar: p = 0,0186, para um limite de 0,0125 (5% ÷ 4 candidatos). O limite não foi afrouxado depois de ver o número.
- **Força relativa.** Correlação de 0,025 a 0,070, com p de 0,0014 no `catboost` em 5 sessões, mas nenhum candidato fica positivo em todos os folds. O universo só tem sobreviventes, o que infla justamente este alvo.
- São 33 comparações nos mesmos folds. Os números do `blend` são os mais otimistas, porque ele foi criado depois de ver os erros dos outros nesses folds.

### Dados excluídos do treino

Só no módulo de ML (`exclusions.py`); as barras no banco não mudam. Foram conferidos os 114 saltos diários acima de 25% (em log) fora do trecho de FII já excluído.

| Trecho | O que há de errado |
|---|---|
| UGPA3 antes de 28/06/2021, NATU3 antes de 02/07/2025 | preço parado, volume zero (plano da fase 1) |
| XPML11 antes de 19/01/2026 | preço dividido por 100 e ajuste incoerente (plano da fase 1) |
| FII antes de 2022 | preço ajustado suspeito (plano da fase 1) |
| RAIZ55 antes de 09/11/2026 | 0,33 vira 10,83 e depois 24,40: parece grupamento sem ajuste |
| JBSS32 antes de 09/06/2025 | dobra de preço no dia em que o BDR substituiu JBSS3 |
| RECR11 de 03 a 06/11/2025 | cai 29% e volta ao mesmo preço quatro dias depois |
| Barra com volume zero, qualquer ativo | repete o preço anterior; pesa em SUZB3, TEND3 e BDRs antigos |

Mantidos como reais: março de 2020, 26/10/2026 (Ibovespa em −13,9%) e as quedas de HAPV3. **Sem confirmação em segunda fonte:** AXIA3 em 22/12/2025 (−22%) e HAPV3 em 13/08/2026 (−33%); foram mantidos. As exclusões de RAIZ55, JBSS32 e RECR11 se baseiam só no formato da série, também sem segunda fonte.

### Limites

- Universo escolhido pela liquidez de hoje (viés de sobrevivência), sem correção.
- Hiperparâmetros não foram buscados, de propósito.
- Com 1.512 sessões e alvo de 63, há cerca de 24 períodos independentes no desenvolvimento. O teste tem pouca força para confirmar ganhos pequenos.
- Seis ativos do universo não recebem previsão hoje, por terem menos de 252 pregões confiáveis.

### Para o próximo ciclo

1. Decidir, **antes** de treinar, se a condição estatística extra continua e se "positivo em todos os folds" admite um fold perto de zero (o `blend` de 21 sessões reprova por −0,1%).
2. Testar centrar a volatilidade pela média do próprio ativo, como no painel de Bollerslev e outros.
3. O período final (19/09/2025 a 23/09/2026) continua fechado e pode ser usado.

Reproduzir: `uv run python -m app.ml.b3.research develop` e depois `final`, em `server/`, sem banco nem chave. A primeira execução baixa os preços para `server/.ml-cache/`. O `final` se recusa a rodar enquanto existir o `cycle.yml` do ciclo encerrado.

## B3-2 — o lado de baixo da faixa de 63 sessões (2026-12-30)

**Pergunta.** Numa carteira com cerca de 45% em um ETF e 55% em renda fixa, o limite de baixo em 3 meses saiu +0,3%. A faixa histórica é otimista demais para quem tem um ativo que subiu?

### Protocolo, escrito antes de medir

Dados, exclusões, folds (6 de 252 sessões) e embargo do ciclo B3-1. Todos os métodos são comparados nas mesmas linhas, com perda média por data. O período final só é aberto, uma vez, se um método for adotado. Ativo com menos história usa o que tiver, com o mínimo atual.

| Método | Definição |
|---|---|
| `atual` | quantis 10/50/90 dos retornos sobrepostos das últimas 756 sessões |
| `janela_252`, `janela_504`, `janela_1260` | o mesmo, com outra janela |
| `centro_zero` | quantis de 756 deslocados para a mediana ficar em zero |
| `centro_cdi` | quantis de 756 deslocados para a mediana ficar no CDI do dia, acumulado no horizonte |
| `escala_ewma` | média exponencial da volatilidade × quantis do retorno padronizado de todos os ativos no treino do fold (`ScaledRange` com a volatilidade da baseline) |

**Medidas:** abaixo do limite inferior (promessa 10%), acima do superior (10%), cobertura (80%) e pinball; no conjunto, por fold e por classe. Intervalo de 95% por bootstrap de blocos de 126 sessões.

**Recortes definidos na origem, sem olhar o futuro:** `subiu` (ativo com alta acima de 20% nas 252 sessões anteriores, em log), `meio_alto` (mediana histórica acima do CDI) e `bolsa_em_queda` (Ibovespa abaixo do valor de 252 sessões antes). Um quarto, `queda_depois` (Ibovespa cai nas 63 sessões seguintes), escolhe pelo resultado: nenhuma faixa honesta acerta 10% nele, e ele serve só para comparar métodos.

**Decisão.**
1. O método atual **falha** se, em 63 sessões, mais de 12,5% dos casos ficarem abaixo do limite inferior no conjunto ou no recorte `subiu`. Sem falha, nada muda.
2. Havendo falha, um candidato só entra se tiver de 7,5% a 12,5% abaixo no conjunto e em `subiu`, cobertura de 75% a 85%, menos casos abaixo que o atual no pior fold e em `bolsa_em_queda`, e pinball no máximo 0,5% pior em 5, 21 e 63 sessões.
3. Entre os que passam, o mais simples: janela, depois centro, depois escala.

**Carteira, com os mesmos preços:** a cada 21 sessões dos folds, 20 carteiras sorteadas de 8 ações e 20 de 5 FIIs, com pesos sorteados, combinadas por `projection.combine`. Serve para saber se a combinação estraga o lado de baixo. Mesmo limite de 12,5%.

### Antes de abrir o período final

Escrito depois dos folds e antes de abrir. Em 63 sessões o `atual` falha: 12,6% abaixo no conjunto e 15,0% em `subiu`. Passam nas condições `centro_zero` e `centro_cdi`. O protocolo não dizia como desempatar os dois centros; vale o mais simples, que também é o único a cumprir o limite nas carteiras de FIIs: **`centro_zero`**. Só ele e o `atual` são medidos no período final. Ele é descartado, e o `atual` fica, se em 63 sessões tiver mais de 12,5% abaixo ou pinball mais de 2% pior que o `atual`.

### De onde veio o +0,3%

WRLD11 até 30/12/2026, retorno em 63 sessões, percentis 10 / 50 / 90. O papel não paga proventos: preço ajustado e fechamento são iguais, então não há erro de ajuste.

| Janela | Percentis |
|---|---|
| 252 | −3,6 / +3,5 / +8,9% |
| 504 | −5,4 / +3,7 / +9,5% |
| **756 (em uso)** | **−2,5 / +5,3 / +12,8%** |
| 1260 | −8,9 / +3,4 / +11,8% |

O ativo caiu 25% em 2022 (−0,286 em log), fora da janela, e subiu nos quatro anos seguintes. Com 35% nele: 0,35 × (−2,5%) = −0,9%. Os 43% de renda fixa a 11% ao ano somam +1,1%. Total, +0,3%. A conta de `projection.py` está certa; o problema é o meio de cada ativo, que repete a alta passada.

### Folds de desenvolvimento, 63 sessões

165.745 linhas, 1.512 pregões. Todas as tentativas.

| Método | Abaixo (10%) | Acima (10%) | Cobertura | Pinball vs. atual | Abaixo em `subiu` | Cobertura em `subiu` |
|---|---|---|---|---|---|---|
| `atual` | 12,6% [7,7; 18,6] | 10,8% | 76,6% | | 15,0% [9,6; 21,2] | 76,6% |
| `janela_252` | 17,3% | 15,2% | 67,5% | +9,7% | 25,1% | 67,3% |
| `janela_504` | 12,1% | 11,8% | 76,2% | +2,8% | 16,4% | 75,6% |
| `janela_1260` | 13,4% | 9,7% | 76,9% | 0,0% | 15,3% | 76,7% |
| **`centro_zero`** | 9,0% [4,8; 14,4] | 15,6% | 75,4% | −2,3% | 9,0% [4,6; 14,7] | 75,5% |
| `centro_cdi` | 11,1% | 12,2% | 76,7% | −3,2% | 10,9% | 76,3% |
| `escala_ewma` | 12,1% | 8,0% | 79,9% | −2,6% | 12,7% | 78,3% |

Abaixo do limite, por fold. Os folds 1 (05/2019 a 05/2020, com a queda da pandemia) e 3 (06/2021 a 06/2022) são os de queda:

| Método | 1 | 2 | 3 | 4 | 5 | 6 | `bolsa_em_queda` | `queda_depois` |
|---|---|---|---|---|---|---|---|---|
| `atual` | 21,9 | 6,6 | 21,1 | 6,7 | 5,7 | 13,4 | 7,6 | 22,8 |
| `janela_252` | 26,4 | 7,3 | 27,3 | 8,9 | 12,8 | 21,1 | 8,7 | 29,9 |
| `janela_504` | 21,9 | 4,5 | 15,0 | 8,4 | 5,8 | 16,8 | 7,6 | 21,2 |
| `janela_1260` | 22,1 | 9,0 | 24,0 | 8,2 | 4,9 | 12,2 | 8,7 | 24,2 |
| **`centro_zero`** | 18,5 | 1,8 | 12,7 | 5,4 | 4,4 | 11,2 | 5,0 | 17,4 |
| `centro_cdi` | 18,9 | 2,0 | 15,1 | 7,4 | 7,6 | 15,8 | 6,3 | 21,0 |
| `escala_ewma` | 20,1 | 1,4 | 23,6 | 7,0 | 6,6 | 14,0 | 6,5 | 23,6 |

Acima do limite, por fold:

| Método | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| `atual` | 18,4 | 7,4 | 2,9 | 16,8 | 7,4 | 11,9 |
| `janela_252` | 21,0 | 7,8 | 8,3 | 25,3 | 8,3 | 20,5 |
| `janela_504` | 18,7 | 7,7 | 3,6 | 21,0 | 8,1 | 11,8 |
| `janela_1260` | 16,4 | 6,9 | 3,2 | 15,2 | 5,5 | 10,9 |
| **`centro_zero`** | 28,2 | 14,6 | 6,3 | 18,3 | 11,1 | 15,3 |
| `centro_cdi` | 25,8 | 14,0 | 4,8 | 12,7 | 6,2 | 9,7 |
| `escala_ewma` | 10,2 | 4,4 | 3,4 | 11,9 | 9,9 | 8,2 |

Por classe, abaixo / cobertura: ações 12,1 / 77,6 → 9,3 / 77,3; ETFs 9,3 / 82,4 → 5,9 / 76,4; FIIs 12,7 / 71,9 → 6,2 / 67,3; BDRs 13,3 / 72,7 → 7,2 / 66,7 (`atual` → `centro_zero`).

Horizontes curtos, abaixo / cobertura / pinball vs. atual:

| Método | 5 sessões | 21 sessões |
|---|---|---|
| `atual` | 10,4 / 79,7 | 11,2 / 78,5 |
| `janela_252` | 10,7 / 78,7 / +0,3% | 12,7 / 75,1 / +3,4% |
| `janela_504` | 10,4 / 79,5 / +0,0% | 11,5 / 77,8 / +0,6% |
| `janela_1260` | 10,7 / 79,5 / +0,1% | 11,6 / 79,0 / −0,1% |
| **`centro_zero`** | 9,2 / 79,5 / −0,2% | 8,6 / 78,4 / −0,8% |
| `centro_cdi` | 9,9 / 79,6 / −0,2% | 10,0 / 78,7 / −1,1% |
| `escala_ewma` | 11,2 / 79,4 / −1,7% | 11,3 / 79,9 / −1,2% |

**Carteiras** com preços reais, 63 sessões, abaixo / cobertura:

| Método | 8 ações (72 datas) | 5 FIIs (29 datas) |
|---|---|---|
| `atual` | 9,5 / 83,1 | 15,0 / 65,7 |
| `janela_252` | 13,8 / 74,4 | 21,9 / 53,4 |
| `janela_504` | 9,2 / 82,5 | 15,0 / 65,7 |
| `janela_1260` | 10,8 / 83,2 | 15,0 / 65,7 |
| **`centro_zero`** | 7,9 / 80,2 | 9,5 / 62,4 |
| `centro_cdi` | 9,5 / 81,1 | 16,2 / 69,5 |
| `escala_ewma` | 12,6 / 83,7 | 10,5 / 72,9 |

A combinação de `projection.py` não estraga o lado de baixo e não mudou.

### Período final, aberto uma vez (63 sessões)

| Método | Abaixo | Acima | Cobertura | Pinball | Abaixo em `subiu` | 8 ações, abaixo | 5 FIIs, abaixo |
|---|---|---|---|---|---|---|---|
| `atual` | 17,7% [12,7; 22,5] | 10,8% | 71,6% | 4,34 | 18,8% | 9,2% | 14,6% |
| `centro_zero` | 11,1% [8,4; 13,7] | 16,3% | 72,6% | 4,17 | 9,5% | 5,0% | 4,2% |

Em 5 sessões, 12,7% → 11,4% abaixo; em 21, 13,3% → 10,7%; pinball igual. `centro_zero` cumpre as duas condições e **foi adotado**.

### O que muda

- A faixa histórica mantém janela, mínimo e largura (em log), e passa a ficar em volta do preço de hoje. O "meio" de cada ativo é zero: o app não promete alta nem queda. No total da carteira, o meio é só o rendimento da renda fixa.
- Vale nos três prazos e também para ativos fora do universo. `range_model` passa de `historical` para `historical-centered`. O que já foi publicado não muda, e o placar soma os dois métodos.
- A mesma faixa é a baseline do próximo ciclo. O número de B3-1 usa a antiga.

### Leitura honesta

- A falha é pequena no conjunto (12,6%, só 0,1 ponto além do limite) e clara em quem subiu (15,0%). Nos folds, o intervalo de 95% de ambos inclui 10%; no período final, não.
- O preço da troca é errar mais para cima: 15,6% dos casos ficam acima do limite superior. Em FIIs e BDRs a cobertura dos folds cai para cerca de 67%, porque a largura histórica já era estreita. Quem quiser corrigir isso precisa mexer na largura, em outro ciclo.
- Em queda forte, nenhuma alternativa cobre 80%: no fold de 2020, 18,5% ficam abaixo mesmo com `centro_zero`.
- `centro_cdi` também passou nas condições por ativo, com pinball um pouco melhor. O desempate não estava escrito antes de medir.
- O período final de 2025/26 está **gasto para a faixa**. Segue fechado para volatilidade e força relativa.
- O universo só tem sobreviventes, o que torna o lado de baixo real provavelmente pior que o medido.

### Fontes

| Fonte | Achado | Uso |
|---|---|---|
| [Boudoukh, Israel e Richardson](https://ideas.repec.org/a/taf/ufajxx/v75y2019i1p17-30.html) (Financial Analysts Journal, 2019; resumo) | Retornos sobrepostos de prazo longo acrescentam pouca informação; a amostra efetiva é pequena. | 756 sessões são 12 períodos de 63. Intervalos por blocos. |
| [Chudý, Karmakar e Wu](https://arxiv.org/pdf/2002.05384) (Empirical Economics, 2020; texto parcial) | Intervalos por quantis perdem cobertura quando o prazo cresce em relação à amostra. | Esperar cobertura abaixo de 80% em 63 sessões e medir cada lado. |
| [Merton](https://www.nber.org/papers/w0444) (J. of Financial Economics, 1980; resumo) | Estimar o retorno esperado por retornos passados é difícil e pede restrições. | Testar centros que não dependem da média passada. |
| [Pástor e Stambaugh](https://www.nber.org/system/files/working_papers/w14757/w14757.pdf) (J. of Finance, 2012; resumo) | A incerteza sobre o retorno esperado aumenta o risco visto por quem investe a prazo longo. | O mesmo. |

Reproduzir, em `server/`: `uv run --group ml python -m scripts.b3_range_study`.
