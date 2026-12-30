# Patrimônio e avisos do sino — contrato para as telas

30/12/2026 · Back-end pronto, telas depois · Branch `feat/patrimonio-e-avisos`

Responde a três perguntas do Início: quanto tenho ao todo, como cheguei aqui mês a mês e para onde pode ir. E traz o sino. Todos os valores dos exemplos são inventados.

## 1. `GET /api/v1/portfolios/{id}/wealth?months=12`

`months` vai de 1 a 60 e inclui o mês atual. 404: carteira não encontrada. 409: carteira simulada. 503: tabelas da carteira ausentes.

```json
{
  "portfolio_id": "11111111-1111-1111-1111-111111111111",
  "name": "Longo prazo",
  "total": 20400.0,
  "invested": 18900.0,
  "result": 1500.0,
  "result_pct": 7.94,
  "value_date": "2026-12-30",
  "oldest_value_date": "2026-12-28",
  "classes": [
    { "asset_class": "stock", "value": 12000.0, "weight_pct": 58.82, "invested": 11000.0, "result": 1000.0, "result_pct": 9.09,
      "items_count": 4, "value_date": "2026-12-29", "oldest_value_date": "2026-12-29", "is_estimated": false },
    { "asset_class": "fixed_income", "value": 6300.0, "weight_pct": 30.88, "invested": 6000.0, "result": 300.0, "result_pct": 5.0,
      "items_count": 2, "value_date": "2026-12-30", "oldest_value_date": "2026-12-30", "is_estimated": true },
    { "asset_class": "fund", "value": 2100.0, "weight_pct": 10.29, "invested": 1900.0, "result": 200.0, "result_pct": 10.53,
      "items_count": 1, "value_date": "2026-12-28", "oldest_value_date": "2026-12-28", "is_estimated": false }
  ],
  "unavailable_classes": [],
  "incomplete": [
    { "key": "EXEM11", "name": "Fundo Exemplo", "asset_class": "fii", "reason": "no_price", "invested": 500.0 }
  ],
  "months": [
    { "month": "2026-11", "until": "2026-11-30", "is_partial": false, "previous_value": 18000.0, "value": 19000.0,
      "contributions": 600.0, "result": 400.0, "income": 35.0, "earned": 435.0, "has_informed_positions": false, "is_estimated": false },
    { "month": "2026-12", "until": "2026-12-30", "is_partial": true, "previous_value": 19000.0, "value": 20400.0,
      "contributions": 1000.0, "result": 400.0, "income": 0.0, "earned": 400.0, "has_informed_positions": false, "is_estimated": false }
  ],
  "year": { "year": 2026, "first_month": "2026-11", "previous_value": 18000.0, "contributions": 1600.0, "earned": 835.0, "income": 35.0, "value": 20400.0 },
  "history_left_out": ["EXEM11"],
  "projections": [
    { "horizon_months": 1, "horizon_sessions": 21, "target_date": "2027-01-28", "confidence_pct": 80,
      "covered_value": 18300.0, "covered_pct": 89.71, "represents_portfolio": true,
      "lower": 17500.0, "middle": 18400.0, "upper": 19400.0,
      "lower_change": -800.0, "middle_change": 100.0, "upper_change": 1100.0,
      "lower_change_pct": -4.4, "upper_change_pct": 6.0, "uses_historical_ranges": true,
      "left_out": [ { "key": "00000000000100", "name": "Fundo Exemplo", "asset_class": "fund", "value": 2100.0, "reason": "no_forecast" } ] }
  ]
}
```

O que a tela precisa respeitar:

- **Classe só aparece se tem algo dentro.** Ordem: maior valor primeiro. `asset_class`: `stock`, `etf`, `fii`, `bdr`, `fixed_income`, `fund`.
- **`unavailable_classes`** não pôde ser lida e não está em valor nenhum. Dizer isso ao lado do total. Vem preenchido enquanto a migration daquela classe não é aplicada.
- **`incomplete`**: `no_price` está fora do total ("R$ 500 aplicados, ainda sem preço"); `no_cost` está no total e fora do resultado; `no_rate` conta pelo valor aplicado.
- **Mês:** `previous_value + contributions + result = value`, no centavo. O último mês termina em `total`. `is_partial`: escrever "até 30/12".
- **`earned`** é o "rendeu" do mês: `result + income`. **`year`** traz a conta do ano pronta: `previous_value + contributions + earned - income = value`, em que `income` são os proventos que foram para a conta. Se `months` não chega a janeiro, `first_month` diz desde quando.
- **`income`** é o provento recebido no mês. Fica fora da conta porque foi para o banco, e o preço cai quando ele é pago. Mostrar ao lado do resultado, senão um FII parece só perder.
- **`has_informed_positions`:** o aporte inclui posição informada sem compra (a planilha de Posição da B3). Não chamar de "você aplicou".
- **`is_estimated`** no mês: algum ativo ainda não tinha fechamento, e vale o preço do negócio ou o primeiro conhecido.
- **Projeção:** `lower`, `middle` e `upper` são só da parte coberta. **Comparar com `covered_value`, nunca com `total`**; o mais seguro é mostrar a variação: "de −R$ 800 a +R$ 1.100 em 1 mês, para 90% da carteira". Se `represents_portfolio` for falso, não apresentar como a faixa da carteira. Lista vazia: nada pode ser projetado.
- Texto sugerido: "Em 8 de cada 10 vezes, o valor deve ficar nesta faixa. Não é promessa, e não conta aportes novos." Com `uses_historical_ranges`: "calculada da oscilação passada".
- Desdobramento sem lançamento derruba o valor do ativo. O aviso disso continua em `/summary` (`open_issues`).

**Idas ao banco:** 13 sem renda fixa nem fundos (carteira, lançamentos, importações, ativos, fechamentos, proventos, 2 de previsão, 3 da renda fixa e 2 dos fundos), mais as de CDI, cadastro e cotas quando há papéis. As contas gastam cerca de 0,08 s de CPU neste PC com 30 ativos e 1.500 lançamentos; no servidor de 0,1 CPU, espere perto de 1 s, além da rede. Não cresce com o número de ativos; cresce uma ida a cada 1.000 lançamentos ou proventos.

## 2. `GET /api/v1/notifications`

Junta todas as carteiras reais da pessoa. Sem parâmetro. 503 enquanto a migration não for aplicada: esconder o contador e mostrar "Avisos ainda não disponíveis".

```json
{
  "items": [
    { "key": "order_answer:3f0c9a1be2d47758a1b2c3d4", "kind": "order_answer", "importance": "high", "date": "2026-12-28",
      "title": "Você executou a ordem de EXEM3?", "detail": ["Sua carteira só muda depois que você responder."],
      "target": { "screen": "order", "symbol": null, "order_id": "22222222-2222-2222-2222-222222222222" }, "is_read": false },
    { "key": "payout_paid:91d2aa03be2d47758a1b2c3d", "kind": "payout_paid", "importance": "medium", "date": "2026-12-28",
      "title": "EXEM11 pagou rendimento", "detail": ["Você recebeu ", { "money": 35.0 }, ", em 28/12."],
      "target": { "screen": "payouts", "symbol": null, "order_id": null }, "is_read": true }
  ],
  "unread_count": 1,
  "omitted_count": 0,
  "read_rule_changes": ["rule_change:2027-01-exemplo@2026-12-31"]
}
```

`detail` são pedaços de uma frase, no formato que `<PersonalText>` já usa: `{ money }` e `{ units }` vêm separados para "Ocultar valores" funcionar.

| `kind` | Quando | Importância | `target.screen` |
|---|---|---|---|
| `order_answer` | ordem preparada em outro dia, sem resposta; várias viram um aviso | alta | `order` ou `orders` |
| `quantity_difference` | quantidade diferente da informada pela B3; várias viram um aviso | alta | `differences` |
| `maturity` | título vence em até 30 dias; de novo a 7 dias | média; alta na última semana | `fixed_income` |
| `payout_paid`, `payout_announced` | últimos 14 dias; mesmo ativo e dia, um aviso | média | `payouts` |
| `material_fact` | fato relevante nos últimos 14 dias; um aviso por empresa. Manchete não entra | média | `asset_news` |
| `out_of_range` | preço fora da faixa que venceu; só a mais recente do ativo | baixa | `asset` |
| `risk_change` | risco mudou e continua mudado | baixa | `asset` |
| `rule_change` | mudança de regra aprovada: **o site acrescenta** | média | `/mudancas/{id}` |

Ordem: importância, data, peso no que foi aplicado. Fora os de importância alta, no máximo 5 por dia e 20 ao todo; `omitted_count` conta o que ficou de fora.

**Mudança de regra.** Os textos aprovados existem só no pacote do site, e a API não os vê. `withRuleChange()`, em `web/app/utils/notifications.ts`, recebe a resposta, `ruleChanges` de `#build/mudancas` e as posições, e devolve a lista e a contagem finais. Rascunho nunca entra, porque o build o descarta. Hoje "já aberta" também é guardado no aparelho (`CHANGES_OPENED_KEY`); ao ligar o sino, use só a leitura da API.

**Idas ao banco:** 10 com uma carteira (leituras, carteiras, lançamentos, importações, ativos, proventos, ordens, notícias e 2 de previsão), mais 1 se houver Posição importada, mais 3 da renda fixa. Chamar ao abrir o app e depois de marcar; não fazer consulta repetida: os dados mudam uma vez por dia.

## 3. `POST /api/v1/notifications/read`

`{ "keys": ["payout_paid:91d2…"] }`, de 1 a 50 chaves. Responde 204; repetir não muda nada. "Marcar todos" envia as chaves da lista. Aceita `rule_change:…`. Se o assunto mudar (outro fato relevante, outra quantidade), a chave muda e o aviso volta a ser não lido.

## 4. Pesquisa e método

### Projeção

| Fonte | Achado | Decisão |
|---|---|---|
| [Rosenberg e Schuermann, Fed de Nova York](https://www.newyorkfed.org/research/staff_reports/sr185.html) (resumo) | Somar os riscos como se andassem juntos exagera de 30% a 40%. Combinar os quantis com as correlações medidas fica perto do modelo completo. | Largura da carteira = raiz de `d' R d`, com `d` a distância do meio ao limite de cada ativo. Para baixo e para cima, separadas. |
| [Longin e Solnik](https://econpapers.repec.org/RePEc:bla:jfinan:v:56:y:2001:i:2:p:649-676) (Journal of Finance, 2001; resumo) | A correlação sobe em mercados em queda. | A correlação medida anda 25% do caminho até 1. |
| [Ledoit e Wolf](https://econ-papers.upf.edu/papers/691.pdf) (resumo) | A matriz medida tem erro e melhora puxada para um alvo simples. | Mesma direção; negativa conta como zero. |

**Teste com dados sintéticos** (fator comum, caudas grossas, faixa de cada ativo tirada só do passado; 1.500 sorteios por caso). Alvo: 80% dos resultados dentro da faixa, aceito de 75% a 85%.

| Caso | Soma simples | Correlação medida | **25% até 1 (usado)** | 50% até 1 |
|---|---|---|---|---|
| 1 mês, 3 / 8 / 20 ativos | 87 / 93 / 95% | 81 / 78 / 78% | **82 / 84 / 85%** | 84 / 88 / 90% |
| 3 meses, 3 / 8 / 20 ativos | 84 / 91 / 95% | 75 / 77 / 76% | **78 / 81 / 83%** | 81 / 85 / 88% |
| Correlação dispara depois, 1 / 3 meses | 87 / 83% | 61 / 60% | **71 / 69%** | 79 / 75% |
| Dispara e a oscilação sobe 50% | 67 / 66% | 43 / 42% | **52 / 49%** | 59 / 56% |

Foram duas rodadas. Na primeira, a correlação medida ficou dentro da margem em 5 de 6 casos estáveis e falhou no caso de crise; os candidatos intermediários entraram só na segunda, com outro sorteio. O de 25% passou em 5 de 6 e ficou a 0,1 ponto do limite no sexto (85,1%), com erro quase igual ao da correlação pura e bem melhor em crise. É uma escolha de julgamento entre dois resultados próximos, não uma vitória clara.

**Limites.** Em crise a faixa falha mais: metade das vezes no pior caso testado. Não houve teste com preços reais, porque o repositório não os tem. O placar público mede os ativos, não a carteira. FII pouco negociado mostra correlação diária menor que a verdadeira. Renda fixa entra sem oscilação, pela taxa ou pelo último CDI: um título público vendido antes do vencimento pode valer menos. Tudo antes do imposto. As faixas contam os proventos do período. Com menos de 60 pregões em comum, dois ativos contam como se andassem juntos.

### Avisos

| Fonte | Achado | Decisão |
|---|---|---|
| [FCA, experimento com mais de 9 mil pessoas](https://www.fca.org.uk/publications/research-notes/research-note-digital-engagement-practices-trading-apps-experiment) (resumo e [nota à imprensa](https://www.fca.org.uk/news/press-releases/fca-keeps-trading-apps-under-review-over-gaming-concerns)) | Notificações aumentaram os negócios em 11% e a fatia de investimentos de risco em 8%. | Sem push, sem variação do dia, sem "aproveite". O aviso conta o efeito na carteira. |
| [Nielsen Norman Group](https://www.nngroup.com/articles/push-notification/) (texto) | Mais de cinco de uma vez devem virar uma mensagem; separar o que pede ação do que só informa; o padrão já deve ser contido. | Limite de 5 por dia, agrupamento por assunto, três níveis de importância. |

## 5. Ligar renda fixa e fundos

Feito. Um ponto só: `get_off_exchange_books`, em `server/app/controllers/deps.py`. Ele devolve, por classe, uma função que recebe o id da carteira e entrega o `OffExchangeBook`. O patrimônio e o sino usam o mesmo.

O contrato ganhou dois campos **opcionais** em `OffExchangePosition`, porque sem eles não há projeção pela taxa nem aviso de vencimento:

- `maturity`: data de vencimento;
- `annual_rate`: taxa bruta anual esperada, em fração (0,12 = 12%). Para 110% do CDI, mandar o CDI anual vezes 1,10. `None` usa 100% do CDI.

## 6. Previsão para ativo fora dos 150

`b3-forecast` publicava só o universo de previsão, então um ativo da carteira fora dele tinha preço e nenhuma faixa. Agora, depois do universo, o job publica a **faixa histórica** dos outros ativos com preço diário e 252 pregões de história.

- Marcados com `range_model = historical-outside-universe`. Não treinam nem comparam modelos.
- **Não entram no placar:** `b3-evaluate` não os compara. Por isso também não geram aviso de preço fora da faixa; o de risco, sim.
- Não se sabe de quem é o ativo: basta estar ativo.

## 7. Segurança

`notification_reads` guarda a pessoa, a chave e a data. RLS por `auth.uid()`, sem `UPDATE`, sem acesso de `anon` nem dos jobs. A chave é um resumo do assunto e não diz qual é o ativo. Ficam as 500 leituras mais recentes de cada pessoa. Entra na cópia dos dados e some com a conta.

## 8. Aceite

- [x] Total por classe com livros falsos de renda fixa e fundos
- [x] Conta do mês fecha no centavo; ativo sem preço não vira queda
- [x] Projeção com cobertura, confiança e o que ficou de fora
- [x] Avisos com leitura, limite e agrupamento
- [x] RLS, limite de linhas, exclusão da conta e número de consultas no Postgres local
- [x] Ligar os livros reais (integração)
- [ ] Telas

## 9. O que o Início v5 usa (branch `feat/dados-das-telas`)

O Início abre com **três chamadas**: `/portfolios`, `/portfolios/{id}/wealth` e `/notifications`. Os tipos estão em `web/app/types/openapi.d.ts`.

| Parte da tela | De onde vem | Regra |
|---|---|---|
| Valor grande | `total` | |
| "+R$ 6,83 no último pregão" | `day.change`, `day.change_pct`, `day.session_date` | A porcentagem é sobre a carteira toda. `day` nulo: a frase some. |
| O que mexeu no valor | `day.items` | Somam `day.change` no centavo. `change_pct` é do preço. Só bolsa. `without_close`: sem fechamento nesse pregão, fora da soma. |
| Quanto rendeu em cada mês | `months[].earned` | Sempre um item por mês pedido. `exists: false` é mês antes da carteira: sem barra e sem número. "Sua carteira começou em…" vem de `started_on`. |
| Para onde pode ir | `months[].value`, `months[].contributions_total`, `projections[].whole` | `whole` já está na escala do total, com porcentagem sobre ele; o que não tem projeção entra parado. `whole` nulo ou lista vazia: gráfico sem faixa. |
| Vai cair na conta | `upcoming` | Proventos e vencimentos até um ano à frente. |
| 2026 em uma conta | `year` | `previous_value + contributions + earned − income = value`, no centavo. |
| "A 100% do CDI" | `year.cdi` | `difference` negativo: o CDI teria rendido mais. Nulo: a frase some. |
| Para ver agora | `see_now` de `/notifications` | Chaves de até 3 avisos de `items`, já em ordem. Não é outra regra. |
| Sino | `items` de `/notifications` | Três blocos: `see_now`, o resto, e "Nos jornais" (`kind: "news"`). |

**Quadradinho do aviso:** cor de `asset_class` (nula: neutra). Em `maturity`, o dia de `event_date`; nos outros, `label`.

**`upcoming`:** `basis: "estimated"` → "vencimento, estimado". `basis: "current_value"` → a taxa não é conhecida: `amount` é o valor de hoje; escrever "vale R$ X hoje", nunca "vai cair". `tax`: `deducted` → "sem o imposto"; `unknown` → "antes do imposto".

**Manchete:** `title` é o texto do jornal, `source_name` é o nome dele e `target.url` é o link. Abrir em outra aba com `rel="noopener noreferrer"`, sempre como texto, nunca como HTML.
