# CONTEXT.md — glossário do domínio

Vocabulário único do projeto (back-end, API, front-end e docs). Use estes termos; evite os sinônimos indicados. Decisões de arquitetura ficam em `docs/adr/`.

| Termo | Definição | Evitar |
|---|---|---|
| **Ativo** | Algo que se negocia em um **mercado** e pode estar em uma carteira, ex.: `PETR4` na B3 ou `BTCUSDT` em cripto. Identificado por mercado e símbolo. | "moeda", "papel", "ticker" (reservado ao snapshot 24h) |
| **Símbolo** | Código do ativo dentro do mercado, sempre em caixa alta e com `translate="no"` na UI. | "ticker" |
| **Mercado** | `b3` (modo Ações, principal) ou `crypto` (modo Cripto). Define calendário, moeda e regras de negociação. | "bolsa" para cripto |
| **Tipo de ativo** | Na B3: ação, ETF, FII ou BDR. Em cripto: criptomoeda. | "classe" sem qualificar |
| **Rastreado** (`tracked`) | Ativo que faz parte do **universo de análise**: tem candles em `klines_1d` (e, por consequência, features e previsões). A tabela `symbols` também guarda todo par visto pelo job de tickers 24h (~735), que **não** é rastreado. O flag é derivado dos dados (view `symbols_with_tracking`), nunca digitado à mão; `GET /api/v1/symbols` devolve todos com `tracked: bool` (obrigatório) e aceita `?tracked=true`. | "ativo ativo", "listado", "suportado" |
| **Timeframe** | Granularidade das velas: `15m`, `1h`, `1d`. `24h` é apenas um sinônimo legado de `1d` aceito pela API (tabela `features_24h`); o front usa só os três canônicos. | "intervalo", "período" |
| **Kline** / **vela** / **candle** | Linha OHLCV de `klines_{tf}` (`open_time`, `open`, `high`, `low`, `close`, `volume`…). A API devolve **newest-first**, sem paginação (`limit` ≤ 1000). | "barra", "preço" (genérico) |
| **Feature** / **indicador** | Linha calculada de `features_{tf}` keyed por `timestamp`: SMA 20/50/200, EMA 12/26, RSI 14, MACD (linha, sinal, histograma), Bollinger (sup/méd/inf, largura), ATR 14, desvios vs SMA, variação % de preço, variação de volume 24h, SMA de volume, spread bid-ask, desequilíbrio do book. É a entrada dos modelos de ML. | "métrica", "sinal" |
| **Warm-up** | Janela inicial em que um indicador é `null` porque ainda não há velas suficientes para a janela de cálculo (ex.: SMA 200 só a partir da 200ª vela). É **normal**, não erro: no gráfico vira gap (`WhitespaceData`), na legenda `—` + "warm-up até <data>" ou "faltam N velas". | "dado faltante", "bug" |
| **Snapshot 24h** / **resumo 24h** | Linha mais recente de `ticker_24hr_history` por ativo (`/tickers/24h`): último preço, variação, abertura/máx/mín, preço médio ponderado, bid/ask, volumes, nº de trades. Atualiza **de hora em hora**. | "ticker" isolado, "cotação ao vivo" |
| **Snapshot** (selo) | Declaração de frescor na UI: "Velas: 19 ago 00:00 UTC · há 6 h". Candles e indicadores atualizam **1×/dia (~00:05 UTC)**; nada é tempo real. | "live", "ao vivo", "tempo real" (proibidos na UI) |
| **Cotação atual** | Preço da B3 pedido na hora em `/quotes`, com cerca de 15 min de atraso e nunca gravado (ADR-0015). A tela mostra a hora do negócio. O fechamento gravado continua sendo a base do rendimento. | "ao vivo", "tempo real" |
| **Stale** / **dados velhos** | Estado do selo quando a última vela passa de 26 h (15m/1h) ou 50 h (1d), ou o snapshot 24h passa de 2 h. Mostra aviso; nunca bloqueia o gráfico. | "offline", "erro" |
| **Linha de corte** | Linha vertical tracejada após a última vela observada; à direita fica a área reservada à **previsão** (marco ML). | "agora", "presente" |
| **Previsão** / **forecast** | Saída dos modelos: curva de 1–7 dias por ativo em `/api/v1/forecasts` (tabelas `predictions`/`model_metrics`, run diário ~00:15 UTC). A UI reserva a aba "Previsões" e o slot à direita da linha de corte. | "predição", "projeção" |
| **Horizonte** | Distância da previsão em dias (`horizon_days`, 1–7). O modelo é multi-horizonte: um run gera a curva inteira de 7 pontos por ativo. | "janela" (reservado a lookback), "período" |
| **Banda de incerteza** | Intervalo `pred_lower`/`pred_upper` em torno da previsão, derivado dos quantis do erro de validação; alarga com o horizonte. | "margem de erro", "confiança" (sem qualificar) |
| **Skill score** | `1 − MAE_modelo / MAE_naive` na validação. Métrica central do marco de ML: positivo = bate o random walk; RMSE isolado não decide nada. | "acurácia" (genérico) |
| **model_version** | Identificador `{data}-{git_sha}-{tipo}` que liga cada previsão (`predictions`) às métricas da rodada (`model_metrics`); `tipo` é o candidato (`drift`, `ridge`, `gbm`, `ensemble-a-b`; rodadas até 12/2026 podem citar `gru`, já removida) e o fallback ganha o sufixo `-fallback-naive`. Rastreabilidade modelo→métrica→previsão. | "versão do treino" |
| **Métricas da rodada** | Erros de validação da rodada que assinou o run vigente (`/api/v1/forecasts/metrics`): MAE/RMSE **em log-retorno** (nunca em USDT — o modelo é global, não existe erro em preço por ativo), acurácia direcional, skill por fold, MAE do naive por horizonte e o recorte por ativo em h=1. `realized_metrics` é o erro **realizado**, preenchido semanalmente pelo `ml-evaluate`. | "MAE em dólar", "precisão" |
| **Confiança** | Por ativo: `round(dir_acc × 100)` no horizonte 1 da validação (0–100). É `null` quando o ativo tem menos de 120 linhas de validação (o mesmo piso de histórico do treino) ou não entrou na validação — a UI mostra `—`, nunca inventa. Não é probabilidade nem intervalo. | "probabilidade", "certeza", "banda" (é outra coisa) |
| **Trajetória** / **nuvem de Monte Carlo** | Sequência de preços simulados, um por horizonte (1–7 dias), a partir da linha de corte. A nuvem é o conjunto de N trajetórias **reais** simuladas pelo job diário (bootstrap dos erros de validação sobre a previsão; determinística por `model_version`) e lida em `/api/v1/forecasts/monte-carlo`. A UI só desenha o que recebe; `simulatedCount` é o número real. Classificação: **melhor**/**pior** = maior/menor preço final; **base** = a mais próxima da mediana final. A faixa 10–90 % da nuvem conta a mesma história da banda de incerteza. | "cenários gerados na tela", "simulação ao vivo", "probabilidade" |
| **Fallback (previsão)** | Previsão naive (random walk) publicada com `is_fallback=true` quando o campeão não passa no gate. A UI mostra a curva, mas o estado degradado fica visível. | "erro", "sem previsão" |
| **Publishable key** vs **service_role** | A publishable key (`sb_publishable_…`, antes "anon key") é a única que pode chegar ao navegador e à API; a service_role só existe nos jobs. | "anon key" (legado), "api key" (ambíguo) |
| **Sessão** | Sessão do Supabase Auth gerida pelo supabase-js no navegador (fluxo implícito, localStorage). A API só valida o access token (JWKS) e aplica RLS. | "token manual", "cookie de auth" |
| **Retenção** | Política de limpeza por tabela: `klines_15m` 7 dias, `klines_1h` 30 dias, `klines_1d` permanente; `features_15m` 180 d, `features_1h` 2 anos, `features_24h` permanente; `ticker_24hr_history` 14 d; `orderbook_tickers` 7 d; `monte_carlo_runs` só a rodada mais recente. | — |

## Carteira, previsão e ordens (B3 e cripto)

Termos da virada de 2026-12-28 (ADR-0005). Os termos acima descrevem o pipeline atual de cripto e continuam válidos para ele.

| Termo | Definição | Evitar |
|---|---|---|
| **Sessão** (pregão) | Dia em que um mercado negocia. Horizonte e janela contam sessões, não dias corridos. Em cripto, todo dia é sessão. Não confundir com a sessão de login. | "dia útil" |
| **Universo** | Ativos que recebem previsão. Na B3, os 150 mais negociados somando os quatro tipos. | "lista", "suportados" |
| **Carteira real** | Posições que a pessoa de fato tem, vindas de arquivo, chave ou cadastro manual. | "wallet" |
| **Carteira simulada** | Posições fictícias. Nunca se soma à real e sempre leva o selo "Simulado". | "demo", "paper" |
| **Posição** | Quantidade de um ativo em uma carteira, com preço médio. | "saldo" (reservado a dinheiro) |
| **Lançamento** | Registro que muda uma carteira: compra, venda, posição informada, ajuste, evento da empresa ou provento recebido. Vem de arquivo, da pessoa ou de uma ordem. | "transação" na tela, "movimento" |
| **Posição informada** | "Hoje tenho X deste ativo", sem a história. Substitui o que os lançamentos anteriores somavam. | "saldo inicial" |
| **Diferença** | Quantidade calculada pelo app que não bate com a informada pela B3. É mostrada, nunca corrigida sozinha. | "erro" |
| **Impressão digital** | Resumo do conteúdo de uma linha do arquivo, com a contagem de linhas iguais. Evita importar a mesma linha duas vezes. | "hash" na tela |
| **Fundo** | Fundo de investimento comprado pelo banco ou corretora, fora da bolsa. Identificado pelo CNPJ da classe na CVM. FII e ETF não entram aqui: são ativos. | "ativo" |
| **Cota do fundo** | Valor de uma unidade do fundo, publicado por dia. Vem da CVM ou, até ela publicar, do extrato. | "preço" |
| **Come-cotas** | Imposto de renda adiantado que o fundo cobra em maio e novembro, tirando cotas. Não é resgate. | "taxa" |
| **Provento** | Dividendo, JCP, rendimento de FII ou outra distribuição. **Anunciado** até ser **pago**. | "dividendo" como termo geral |
| **Data-com** | Último dia em que ter o ativo dá direito ao provento. | "data de corte" |
| **Faixa provável** | Intervalo onde o preço deve ficar no horizonte, com 80% de chance segundo o modelo. | "alvo", "preço-alvo" |
| **Faixa histórica** | Intervalo em volta do preço de hoje, com a largura da oscilação passada, exibido quando nenhum modelo passou no gate. | "previsão" |
| **Força relativa** | Retorno do ativo comparado ao Ibovespa, ou ao Bitcoin em cripto. | "recomendação" |
| **Sinal** | Fato observável sobre um ativo, com motivo, data e horizonte. Nunca manda comprar ou vender. | "recomendação", "oportunidade" |
| **Placar** | Comparação pública entre previsões passadas e o que aconteceu. | "acurácia" sem contexto |
| **Ordem** | Intenção de comprar ou vender, confirmada pela pessoa. Pode ser simulada, preparada ou real. | "trade", "operação" |
| **Ordem preparada** | Ordem montada no app e executada pela pessoa na corretora. | "ordem enviada" |
| **Execução** | Momento em que a ordem vira lançamento. Na simulada, a primeira sessão que **abre depois** da confirmação. | "liquidação" |
| **Preço de referência** | Último preço conhecido quando a pessoa confirmou. Serve para estimar o total, nunca para executar. | "preço da ordem" |
| **Saldo livre** | Dinheiro fictício que ainda pode ser usado: já desconta as compras que aguardam. | "saldo" sem qualificar |
| **Executor** | Quem cumpre a ordem: simulador, a própria pessoa, a corretora de cripto ou o conector local. | "broker" |
| **Conector local** | Programa que roda no computador da pessoa e liga o MetaTrader 5 dela ao app. | "robô", "bot" |
| **Notícia** | Manchete de um veículo, com link, data e fonte. O app não guarda nem abre o texto da matéria. | "artigo", "matéria" |
| **Documento oficial** | Aviso que a empresa ou o fundo entregou à B3 ou à CVM: **fato relevante**, comunicado ou outro. | "notícia" |
| **Assunto** | Do que uma notícia trata: pregão, proventos, empresas, analistas, economia, mundo ou imposto. Sai das palavras do título. | "categoria", "tag" |
| **Rótulo** | Uma palavra que separa as notícias de economia e mundo: Juros, Petróleo, Guerra. | "assunto" |
| **Resumo do pregão** | Índice, dólar, maiores altas e baixas, efeito na carteira e manchetes de fechamento do último pregão. | "leitura do dia", que é o texto por IA |
| **Variação forte** | Sessão em que o ativo se afastou do índice bem mais que o normal dele. Os textos ao lado saíram perto da data; não são a causa. | "motivo", "causa" |
| **Tom das notícias** | Se as manchetes de um ativo são boas, ruins ou neutras. Ainda não existe: depende de teste (ADR-0013). | "sentimento" na tela |
| **Humor do mercado** | O mesmo, para o mercado inteiro. Nunca substitui o tom de um ativo. | "sentimento do investidor" |
| **Dados insuficientes** | Há textos, mas menos que o mínimo para resumir o tom. | "neutro" |
| **Vendido** | Quantidade vezes preço das vendas do mês, antes das taxas. É o que se compara ao limite de R$ 20 mil em ações. | "lucro", "ganho" |
| **Prejuízo a compensar** | Perda de vendas passadas que ainda pode abater ganho do mesmo grupo: ações, ETFs e BDRs em um, FIIs em outro. | "crédito" |
| **Venda não calculada** | Venda sem resultado conhecido, listada com o motivo. Nunca é resultado zero. | "erro" |
| **Renda fixa** | CDB, LCI, LCA, LIG, Tesouro e outros títulos com taxa contratada, sem código de bolsa. Fica fora do resumo de bolsa. | "ativo" para o título |
| **Papel** | Um título de renda fixa da pessoa, identificado pelo código na B3 ou, no Tesouro, pelo nome. | "ativo", "produto" |
| **Aplicação** e **resgate** | Dinheiro que entra em um papel ou sai dele. | "compra", "venda" para CDB |
| **Origem do valor** | De onde vem o valor de um papel: **informado** pela B3, **estimado** ou **valor aplicado**. Sempre aparece junto do valor. | "preço" |
| **Mudança** | Aviso sobre regra ou imposto que afeta investimentos, com fonte oficial e aprovado por uma pessoa. | "notícia" |
| **Patrimônio** | Tudo o que a pessoa tem em uma carteira real: bolsa, renda fixa e fundos. O resumo da carteira continua sendo só a bolsa. | "saldo" |
| **Aportes do mês** | O que entrou menos o que saiu. Provento não conta: ele vai para a conta da pessoa. Posição informada conta pelo preço do dia. | "depósito" |
| **Mesmo dinheiro** | Comparação com o CDI ou o Ibovespa aplicando neles o que a pessoa colocou e tirou, nos mesmos dias. É como o app diz se a carteira rendeu mais ou menos. | "rentabilidade", "retorno" sem dizer de quê |
| **Valor parado** | Valor de um papel ou fundo que não anda porque falta a taxa, o índice ou a cota. Sai das comparações; não é rendimento zero. | "sem rendimento" |
| **De quem depende** | Quem precisa pagar ou ir bem para o dinheiro voltar: o banco emissor, o governo, a empresa ou o fundo imobiliário. | "exposição", "risco de crédito" na tela |
| **Projeção da carteira** | Faixa provável do conjunto do que a pessoa tem hoje, em reais, com a parte da carteira que ela cobre. Um ativo sozinho tem faixa provável, não projeção. | "meta", "promessa", "rentabilidade esperada" |
| **Aviso** | Fato que afeta a carteira, mostrado no sino. Calculado na hora; só a leitura é gravada. | "alerta", "notificação push" |
| **Para ver agora** | Até três avisos que pedem resposta ou têm data próxima, mostrados no Início. São os mesmos do sino. | "tarefas", "pendências" |
| **Assunto** | O que faz dois avisos serem o mesmo. Mudou o assunto, o aviso volta a ser não lido. | — |
