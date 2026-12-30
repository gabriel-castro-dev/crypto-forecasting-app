# Pesquisa e protocolo da previsão da B3 (fase 4)

Data: 2026-12-30 · ADRs 0004, 0007 e 0008 · Resultados em [experiments.md](experiments.md)

"Texto" quer dizer que o artigo foi aberto e lido nas partes citadas. "Resumo" quer dizer que só o resumo ou a ficha pôde ser aberto.

## 1. O que a literatura diz e o que muda aqui

### Volatilidade

| Fonte | Achado | O que muda para nós |
|---|---|---|
| [Patton, *Volatility Forecast Comparison Using Imperfect Volatility Proxies*](https://www.nber.org/~confer/2006/si2006/efww/patton.pdf) (J. of Econometrics, 2011; texto da versão de 2006) | A volatilidade nunca é observada, só um substituto com ruído. Poucas funções de erro mantêm a ordem certa entre modelos nesse caso; QLIKE e MSE são as mais usadas. | QLIKE é a medida. O alvo é a média dos retornos diários ao quadrado, que não é enviesada. A faixa máxima-mínima entra como variável, não como alvo. |
| [Bollerslev, Hood, Huss e Pedersen, *Risk Everywhere*](https://econpapers.repec.org/RePEc:oup:rfinst:v:31:y:2018:i:7:p:2729-2773.) (Review of Financial Studies, 2018; resumo) | Os padrões de volatilidade são parecidos entre ativos e classes; estimar um modelo só para todos melhora a previsão fora da amostra. | Modelo único para os 150 ativos, não um por ativo. |
| [Christensen, Siggaard e Veliyev, *A Machine Learning Approach to Volatility Forecasting*](https://arxiv.org/pdf/2601.13014) (J. of Financial Econometrics, 2023; texto) | Com poucas variáveis, gradient boosting perde do HAR (erro 22% maior em um mês, tabela 6). Com muitas variáveis, árvores passam na frente, mais ainda em horizonte longo. | HAR linear é o candidato principal; boosting recebe um conjunto mais largo de variáveis. |
| [Pollok, *Can Anything Beat The Benchmark?*](https://arxiv.org/pdf/2506.07928) (capítulo de tese, arXiv; texto) | Entre modelos com cerca de 6.000 variáveis, o HAR teve o menor QLIKE por empresa. | Evidência mais fraca que as anteriores, mas no mesmo sentido: não começar pelo complicado. |
| [Maciel e Ballini](https://revistas.usp.br/rcf/en/article/view/138284) (Revista Contabilidade & Finanças, 2017; resumo) | No Ibovespa e no S&P 500 (2004 a 2014), modelos com a faixa máxima-mínima previram VaR melhor que GARCH. | Usar Parkinson e Garman-Klass, que saem de dados diários. **GARCH por ativo fica fora**: seriam 150 ajustes por fold e mais um teste, com evidência local contrária. |

### Faixa provável

| Fonte | Achado | O que muda para nós |
|---|---|---|
| [Liu e Luger](https://arxiv.org/html/2603.02357v2) (aceito no International Journal of Forecasting; texto do resumo e introdução) | Modelar a escala do retorno e aplicar quantis do retorno reescalado costuma vencer GARCH em risco de cauda. | Candidato `scaled`: volatilidade prevista vezes quantis do retorno padronizado. |
| [Romano, Patterson e Candès, *Conformalized Quantile Regression*](https://arxiv.org/pdf/1905.03222) (texto) | Corrige a cobertura de qualquer modelo de quantis com um trecho separado. A garantia exige dados permutáveis. | Os candidatos de boosting recebem essa correção, assimétrica. Retorno de bolsa **não** é permutável, então a cobertura é medida fold a fold, nunca presumida. |
| [Zaffran e outros, *Adaptive Conformal Predictions for Time Series*](https://arxiv.org/pdf/2202.07282) (texto do resumo e introdução) | Ajustar o nível aos poucos conforme os erros aparecem funciona em séries dependentes. | Fica para depois. Com alvo de 63 sessões, o erro só aparece três meses mais tarde e a correção chegaria atrasada. |

### Força relativa

| Fonte | Achado | O que muda para nós |
|---|---|---|
| [Gu, Kelly e Xiu, *Empirical Asset Pricing via Machine Learning*](https://dachxiu.chicagobooth.edu/download/ML.pdf) (Review of Financial Studies, 2020; texto) | Árvores e redes são melhores, mas o R² mensal por ação é de só 0,33% a 0,40%. Os sinais que mais pesam são momento, liquidez e volatilidade. | Essas três famílias são as variáveis. Correlação de ranking pequena já seria um bom resultado; grande demais é suspeita de vazamento. |
| [Hanauer e Kalsbach](https://ideas.repec.org/a/eee/ememar/v55y2023ics1566014123000274.html) (Emerging Markets Review, 2023; resumo) | Em mercados emergentes, modelos não lineares superam lineares, inclusive em ações grandes e com custos. | Vale tentar boosting. A amostra deles é muito maior que 150 ativos. |
| [Avramov, Cheng e Metzker](https://econpapers.repec.org/RePEc:inm:ormnsc:v:69:y:2023:i:5:p:2587-2619) (Management Science, 2023; resumo) | Boa parte do ganho vem de ações difíceis de negociar. | Nosso universo é o dos mais negociados, onde o ganho tende a ser menor. |
| [Civiletti, Campani e Roquete](https://www.redalyc.org/journal/1230/123064464002/movil) (Brazilian Business Review, 2020; texto) | Há sinal de momento no IBrX 100 de 2009 a 2018, mas poucas diferenças são significativas, e só a 10%. | Momento de 12 meses entra como variável, com expectativa baixa. |
| [Rahimikia, Ni e Wang](https://arxiv.org/pdf/2511.18578) (arXiv, revisto em 2026; texto) | Modelos prontos de séries temporais vão mal em retorno diário; CatBoost e LightGBM são referências fortes, e mesmo assim com R² perto de zero ou negativo. | Confirma o ADR-0008: sem modelo pronto; LightGBM e CatBoost como candidatos. |

Não encontrei estudo publicado que teste estes três alvos, com estes horizontes, em ações, FIIs, ETFs e BDRs da B3.

### Como não se enganar na avaliação

| Fonte | Achado | O que muda para nós |
|---|---|---|
| [Harvey, Liu e Zhu](https://ideas.repec.org/a/oup/rfinst/v29y2016i1p5-68..html) (Review of Financial Studies, 2016; resumo) | Com tantos testes já feitos, a régua usual de significância não basta. | A confiança exigida é dividida pelo número de candidatos (Bonferroni), e todo teste é registrado. |
| [Hjalmarsson](https://www.federalreserve.gov/pubs/ifdp/2006/853/ifdp853.htm) (Federal Reserve; resumo) | Alvos sobrepostos exigem corrigir a estatística t; os erros-padrão robustos usuais não são a única saída nem a melhor. | O erro-padrão nunca trata dias seguidos como independentes. |
| [Coroneo e Iacone](https://eprints.whiterose.ac.uk/155897/15/jae.2756.pdf) (J. of Applied Econometrics, 2020; texto) | O teste de Diebold-Mariano erra em amostra pequena. Com variância pelo periodograma e distribuição t de 2m graus, m = T^(1/3), o tamanho fica correto. | É o teste usado, sobre a perda **média por data**. Assim 150 ativos no mesmo dia contam como uma observação. |

**Sobrevivência.** O universo é escolhido pela liquidez de hoje. Empresas que faliram ou saíram da bolsa não estão nele, e as que cresceram estão. Isso infla principalmente a força relativa. Não há lista histórica gratuita, então o efeito não é corrigido: ele é um motivo para desconfiar de resultado apertado.

## 2. Protocolo, fixado antes de treinar qualquer candidato

Os números estão em `server/app/ml/b3/protocol.py`.

- **Dados:** Yahoo, desde 2016, retornos com proventos (`adj_close`), por sessão do calendário da B3.
- **Alvos:** horizontes de 5, 21 e 63 sessões. Volatilidade é a média dos retornos diários ao quadrado; faixa é o log-retorno acumulado; força relativa é esse retorno menos o do Ibovespa.
- **Baselines:** média exponencial dos retornos ao quadrado (λ 0,94 em 5 sessões e 0,97 em 21 e 63); quantis dos retornos do próprio ativo nas últimas 756 sessões; zero.
- **Desenvolvimento:** 6 folds de 252 sessões, treino sempre no passado, embargo de 63 sessões.
- **Período final:** as últimas 252 origens com alvo completo, separadas do desenvolvimento por mais 63 sessões. Só o escolhido de cada alvo e horizonte é avaliado nele, uma vez.

| Alvo | Candidatos |
|---|---|
| Volatilidade | `har` (regressão gama com regularização L2 sobre HAR em log), `lightgbm` (objetivo gama), `catboost` (RMSE no log, com correção de escala) |
| Faixa | `scaled` (volatilidade do `har` × quantis do retorno padronizado), `lightgbm` (quantílico), `catboost` (MultiQuantile), os dois últimos com correção conformal no quarto final do treino |
| Força relativa | `ridge`, `lightgbm`, `catboost`, sobre variáveis e alvo em ranking por data |

O objetivo gama não é acaso: o desvio da gama é exatamente duas vezes o QLIKE, então o modelo treina na própria medida em que é julgado.

**Gate**, por alvo e horizonte. Precisa cumprir tudo:

1. Ganho de pelo menos **2%** sobre a baseline no conjunto dos folds. Na força relativa, correlação de ranking média de pelo menos **0,02**.
2. Ganho positivo em cada um dos 6 folds.
3. Teste de Diebold-Mariano unilateral a 5% dividido por 3 candidatos (acréscimo ao plano, pela sobreposição e pelos testes múltiplos).
4. Faixa: cobertura entre 75% e 85% no conjunto dos folds.
5. No período final, ganho de novo acima da mesma margem e, na faixa, cobertura de novo entre 75% e 85%.

Entre os que passam de 1 a 4, segue o de maior ganho. Se ele falhar no 5, o horizonte fica com a baseline; **não se tenta o segundo colocado**, porque isso transformaria o período final em mais um conjunto de escolha.

## 3. O que é "feito à mão" no código atual

Os modelos em si já são de biblioteca: Ridge do scikit-learn, LightGBM e PyTorch. O que é próprio é o que fica em volta deles. Parecer peça por peça sobre `server/app/ml/` (cripto, em produção):

| Peça | Hoje | Parecer | Por quê |
|---|---|---|---|
| `splits.py` | janelas por data, 68 linhas | **Trocar** por `TimeSeriesSplit(test_size, gap)` | Ele divide por linha, então basta aplicá-lo sobre a lista de datas únicas. É o que o código novo faz. |
| `scaling.py` | média, desvio e corte | **Trocar** por `StandardScaler` e `FunctionTransformer(np.clip)` | Mesma conta, sem código para manter. |
| Ajuste do scaler no walk-forward | chamado à mão em cada fold | **Trocar** por `Pipeline` | O `Pipeline` só ajusta com o que recebe em `fit`, o que elimina uma forma comum de vazamento. |
| `metrics.py`: MAE e RMSE | duas funções | **Trocar** por `mean_absolute_error` e `root_mean_squared_error` | Idênticas. |
| `metrics.py`: acerto de direção e skill | duas funções | Manter | O scikit-learn não tem as duas com esta definição. São poucas linhas e definem o que aparece na tela. |
| `baselines.py`: `RidgeBaseline` | um Ridge por horizonte, em laço | **Simplificar** | `Ridge` aceita vários alvos de uma vez. |
| `walkforward.py` | laço de treino e avaliação | Manter | `cross_val_predict` não aceita folds que não cobrem toda a série. |
| `ensemble.py` | média de dois modelos | Manter ou remover | `VotingRegressor` não aceita vários alvos. No último backtest registrado, só o `drift` superava o naive, então o ensemble nem era formado. |
| `gates.py`, `selection.py` | regras de publicação | Manter | É regra do produto, não estatística de prateleira. |
| Laço de treino da `gru.py` | épocas, lotes e parada antecipada, 234 linhas | **Remover o modelo** | Skorch ou Lightning trocariam o laço por outra dependência. O problema é outro: a GRU perde do naive (−0,0079), é a parte mais longa do código e a única razão para instalar o PyTorch. O ADR-0008 já diz que ela só volta se vencer. |
| `backtest/`, `montecarlo.py`, `monitoring.py` | próprios | Manter | Pequenos e específicos do produto. |

**Proposta, em PR separado:** remover GRU e PyTorch, depois trocar `splits.py`, `scaling.py`, MAE/RMSE e o laço do Ridge, conferindo que as métricas de uma mesma rodada não mudam. Nada disso foi alterado aqui, porque o pipeline está em produção.

**Feito em 2026-12-30**, com a medição em [CR-1](experiments.md). Duas linhas da tabela mudaram com dados novos: desde setembro o `ridge` também supera o naive, então o ensemble volta a ser formado e foi mantido.

### No código novo (`app/ml/b3/`)

| Necessidade | Biblioteca |
|---|---|
| Folds com embargo | `TimeSeriesSplit` sobre os pregões |
| Imputação, escala e categorias | `Pipeline`, `SimpleImputer`, `StandardScaler`, `OneHotEncoder` |
| HAR com perda QLIKE | `GammaRegressor` |
| Boosting | LightGBM (`gamma`, `quantile`) e CatBoost (`MultiQuantile`) |
| Pinball | `mean_pinball_loss` |
| Quantis p e t | `scipy.stats` |

Ficou próprio, de propósito:

- **QLIKE**, uma linha, porque o gate precisa do valor de cada linha e `mean_gamma_deviance` só devolve a média. Um teste confere os dois.
- **Diebold-Mariano com variância pelo periodograma**, dez linhas: scipy e scikit-learn não trazem essa versão do teste.
- **Correção conformal**, três linhas de `np.quantile`. O `ConformalizedQuantileRegressor` da [MAPIE](https://mapie.readthedocs.io/en/v1.2.1/generated/mapie.regression.ConformalizedQuantileRegressor.html) faz a mesma conta assimétrica, mas pediria três modelos separados no CatBoost, que aqui treina os três quantis juntos.
- **`arch`** não entrou: serviria para GARCH, que ficou fora dos candidatos.

## 4. Segunda rodada, registrada antes de treinar

Escrita depois de ver, **só nos folds de desenvolvimento**, os três candidatos de volatilidade e os da faixa em 5 sessões. O período final segue fechado.

**Diagnóstico.** Fora da crise de 2020, o `har` prevê volatilidade de 0,26 a 0,46 (em log) acima do realizado; a média exponencial erra de 0,03 a 0,16. O treino carrega o nível de 2020 para anos calmos. Já na virada do regime ele acerta mais que a baseline em vários folds. São erros diferentes, o caso clássico para combinar previsões ([revisão de Wang, Hyndman, Li e Kang](https://arxiv.org/abs/2205.04216), International Journal of Forecasting, 2023; resumo).

**Candidatos novos, um por alvo:**

- Volatilidade, `blend`: média geométrica, com pesos iguais e fixos, do `har` e da média exponencial.
- Faixa, `blend`: o mesmo `scaled`, com essa volatilidade.

Sem ajuste de pesos, porque pesos escolhidos nos folds seriam mais uma busca. A força relativa não ganha candidato novo. O teste estatístico passa a ser dividido por **4** nesses dois alvos. É a última rodada deste ciclo: o que não passar fica com a baseline.
