# ADR-0015 — Preço atual pedido na hora, com 15 minutos de atraso e sem gravar

Data: 2026-12-30 · Status: aceito · Altera o ADR-0006 (a API passa a consultar uma fonte externa durante a requisição, só para o preço atual)

## Contexto

A pessoa abre uma ação e quer ver o preço de agora, atualizando sozinho. Hoje ela vê o fechamento gravado pelo job, e um ativo recém-importado fica "Sem preço ainda" até a manhã seguinte. A API roda no plano grátis do Render (0,1 CPU, 512 MB, um processo) e o projeto só usa fontes gratuitas.

## O que foi medido

Em 30/12/2026, das 10h06 às 10h38 de Brasília, com PETR4 (ação), BOVA11 (ETF), HGLG11 (FII) e AAPL34 (BDR), poucas chamadas por fonte, a partir de um computador no Brasil. **Não foi medido a partir do Render.**

| Fonte | Atraso visto | Vários por chamada | Navegador direto (CORS) | Observação |
|---|---|---|---|---|
| Yahoo `v8/finance/spark` | 15,0 a 15,9 min nos quatro | sim, até 20; com 25 responde 400 | não | 0,2 s por chamada; pede cache de 45 s |
| Yahoo `v8/finance/chart` | igual | não | não | 0,2 a 0,5 s |
| Yahoo `v7/finance/quote` | — | sim | não | 401 sem sessão |
| Yahoo WebSocket (`streamer.finance.yahoo.com`) | 15,0 min (mediana de 1.045 mensagens em 25 min) | sim | conecta | sem documentação nem promessa de continuar |
| B3 `cotacao.b3.com.br/mds` | igual ao do Yahoo nas ações, no FII e no BDR; no BOVA11 já havia preço às 10h13, com menos atraso | não | sim | sem hora do negócio nem contrato público |
| brapi sem chave | preço do dia anterior às 10h13 | 2 funcionaram | sim | só PETR4, MGLU3, VALE3 e ITUB4 |
| Binance WebSocket (`data-stream.binance.vision`) | menos de 0,1 s | sim | sim | sem chave; 1 mensagem por segundo |

- **O atraso não é defeito da fonte.** A B3 define "atraso" como 15 minutos ou mais depois do negócio, e é com esse atraso que Yahoo, Google e TradingView mostram a B3 ([Política de Consumo](https://b3.com.br/data/files/4F/25/23/55/5D881A10F75B881AAC094EA8/Politica%20de%20Consumo%20de%20Market%20Data%20B3%20V1.2.1.pdf), [Yahoo](https://help.yahoo.com/kb/SLN2310.html), [TradingView](https://www.tradingview.com/blog/en/b3-data-available-in-tradingview-widgets-41743)).
- **A B3 pede contrato de quem distribui preços do dia, em tempo real ou com atraso**, com taxa fixa; o tempo real soma taxa por uso. Dados do dia anterior para trás são livres ([perguntas frequentes](https://b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/distribuidores/perguntas-frequentes/)).
- **Plano pago também não resolve:** a brapi atualiza a cada 30 minutos no grátis, 15 no Startup e 5 no Pro ([preços](https://brapi.dev/pricing)).
- Não foi achado WebSocket gratuito, documentado e sem atraso para a B3.
- Antes do primeiro negócio do dia, o Yahoo zera a variação. Ela só vale depois que o ativo negocia no dia.
- O último negócio de um ETF saiu às 18h19 de 29/12, com o pregão encerrado às 18h.

## Decisão

1. **B3: o site pergunta à API, que pergunta ao Yahoo.** `GET /api/v1/quotes?symbols=…`, até 40 códigos, com login. A fonte fica atrás da porta `LiveQuotesProvider`.
2. **Cache em memória, igual para todos, por 60 s** com o pregão aberto e até 30 min com ele fechado. Quem pede o mesmo ativo ao mesmo tempo espera a mesma busca. Com o cache quente, a API nem abre o banco. Nada é gravado.
3. **Falha não derruba a tela.** Uma tentativa, limite de 4 s, e a fonte descansa 60 s. O preço lido há menos de 1 h ainda serve, com a hora dele; depois disso vem o último fechamento, marcado como `close`.
4. **Só ativo cadastrado chega à fonte**, para a rota não virar um acesso livre ao Yahoo.
5. **Polling guiado pela API.** A resposta diz em quantos segundos pode haver preço novo: 60 com o pregão aberto, ou o tempo até a próxima abertura mais o atraso. O site só pergunta com a aba visível e espaça as tentativas quando há erro.
6. **Cripto: WebSocket da Binance direto no navegador**, só na página do ativo e com a aba visível. Não passa pela API.
7. **A tela diz a hora do negócio e "atraso de cerca de 15 min".** Não usa "ao vivo" nem "tempo real".
8. **`/summary` usa o preço atual só para quem não tem fechamento**, com a data e a hora dele (`price_at`). Quem tem fechamento continua com o fechamento, e o site aplica o preço do momento por cima.
9. **Rendimento incompleto não aparece.** Ele só conhece ativos com fechamento. Quando os que faltam passam de 5% do custo da carteira, ou o custo não é conhecido, `year` e `points` vêm vazios e `awaiting_prices` diz quais faltam.

## Por que não as outras opções

- **WebSocket entre o site e a nossa API:** com dado que já chega 15 minutos atrasado e muda na tela uma vez por minuto, não deixa nada mais novo. Prenderia conexões num servidor de 0,1 CPU.
- **WebSocket do Yahoo no navegador:** entrega o mesmo atraso, por um canal não documentado, em formato binário, e amarra o site a ele.
- **B3 direto do navegador:** funciona hoje, mas é uma chamada por papel, sem hora do negócio, por um endereço sem documentação. Fica como candidata a reserva.
- **Widget do TradingView:** mesmo atraso, visual alheio, e não calcula o valor da carteira.

## Custo estimado

Por pessoa com a tela aberta e visível durante uma hora de pregão:

| | Chamadas |
|---|---|
| Site → API | 60 |
| API → Yahoo | no máximo 60 (carteira de até 20 ativos) ou 120 (até 40); menos quando os ativos coincidem com os de outra pessoa |
| Com a aba escondida ou o pregão fechado | 0 (ou 1 ao abrir a tela) |
| Cripto | 0 na API; cerca de 0,8 MB por hora vindos da Binance |

Preço mais velho possível: 15 min da fonte + 1 min de cache + 1 min de espera do site, cerca de 17 min. Se o ativo ficou sem negociar, a hora do último negócio mostra isso.

Uma tela visível mantém a API acordada. Mesmo ligada o mês inteiro, seriam 744 das 750 horas grátis do Render ([limites](https://render.com/docs/free)).

## Riscos

- **O Yahoo proíbe acesso automatizado sem permissão** (ver ADR-0006) e pode bloquear o endereço do Render, que é compartilhado. Sinal no log: `Cotações de yahoo falharam`. O app volta ao fechamento sozinho.
- **O app não tem contrato com a B3 para mostrar preço do dia**, nem com atraso. O fechamento do dia anterior, que o app já mostrava, não precisa de um. Aceito por ora, num app gratuito e pequeno; o mantenedor decide se continua assim. Para desligar, basta tirar a rota `/quotes` (o site desiste ao receber 404) e o `live` de `get_portfolio_service`: tudo volta ao fechamento.
- O limite do Yahoo não é publicado. Se crescer o uso, o próximo passo é renovar numa chamada só todos os ativos pedidos no último minuto.
- O cache é por processo: com mais de um, cada um faz as próprias buscas.

## O que mudaria com servidor pago

- **Servidor sempre ligado (Hostinger, ADR-0012):** some a espera para acordar, e o IP próprio reduz o risco de bloqueio por uso alheio. O atraso de 15 min **não muda**.
- **Dado pago:** tempo real da B3 exige contrato de distribuição, com ela ou com um distribuidor. A troca seria um adaptador novo e, aí sim, faria sentido um WebSocket nosso.
- **Conta da própria pessoa numa corretora:** o conector local (ADR-0009) pode ler a cotação que ela já recebe, sem o app redistribuir nada. É o caminho gratuito mais promissor para tempo real; ainda não foi testado.
