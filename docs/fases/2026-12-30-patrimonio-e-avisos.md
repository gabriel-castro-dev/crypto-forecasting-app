# Patrimônio e avisos do sino — contrato para as telas

30/12/2026 · Back-end pronto, telas depois · Branches `feat/patrimonio-e-avisos` e `feat/dados-das-telas`

Responde a três perguntas do Início: quanto tenho ao todo, como cheguei aqui mês a mês e para onde pode ir. E traz o sino. Todos os valores dos exemplos são inventados.

## 1. `GET /api/v1/portfolios/{id}/wealth?months=12`

`months` vai de 1 a 60 e inclui o mês atual. 404: carteira não encontrada. 409: carteira simulada. 503: tabelas da carteira ausentes.

Exemplo completo na seção 10.

O que a tela precisa respeitar:

- **Classe só aparece se tem algo dentro.** Ordem: maior valor primeiro. `asset_class`: `stock`, `etf`, `fii`, `bdr`, `fixed_income`, `fund`.
- **`unavailable_classes`** não pôde ser lida e não está em valor nenhum. Dizer isso ao lado do total. Vem preenchido enquanto a migration daquela classe não é aplicada.
- **`incomplete`**: `no_price` está fora do total ("R$ 500 aplicados, ainda sem preço"); `no_cost` está no total e fora do resultado. Os outros contam pelo valor aplicado: `no_rate`, a pessoa pode informar a taxa; `no_index`, a taxa é conhecida e o índice não (IPCA), então **não pedir a taxa**; `no_quota`, o fundo ainda não publicou a cota.
- **Mês:** `previous_value + contributions + result = value`, no centavo. O último mês termina em `total`. `is_partial`: escrever "até 30/12".
- **`earned`** é o "rendeu" do mês: `result + income`. **`year`** é sempre o ano inteiro, mesmo com `months=3`.
- **`income`** é o provento recebido no mês. Fica fora da conta porque foi para o banco, e o preço cai quando ele é pago. Mostrar ao lado do resultado, senão um FII parece só perder.
- **`has_informed_positions`:** o aporte inclui posição informada sem compra (a planilha de Posição da B3). Não chamar de "você aplicou".
- **`is_estimated`** no mês: algum ativo ainda não tinha fechamento, e vale o preço do negócio ou o primeiro conhecido.
- **Projeção:** `lower`, `middle` e `upper` são só da parte coberta. **Comparar com `covered_value`, nunca com `total`**; o mais seguro é mostrar a variação: "de −R$ 800 a +R$ 1.100 em 1 mês, para 90% da carteira". Se `represents_portfolio` for falso, não apresentar como a faixa da carteira. Lista vazia: nada pode ser projetado. Para o gráfico, usar `whole` (seção 9).
- Texto sugerido: "Estimativa, não promessa: nos testes com o passado, os preços ficaram dentro da faixa em cerca de 3 de cada 4 vezes. Não conta depósitos novos." O alvo é 80%, mas o medido em 3 meses foi 75%. Com `uses_historical_ranges`: "calculada da oscilação passada".
- Desdobramento sem lançamento derruba o valor do ativo. O aviso disso continua em `/summary` (`open_issues`).

**Idas ao banco:** 14 sem renda fixa nem fundos (carteira, lançamentos, importações, ativos, fechamentos, proventos, 2 de previsão, 3 da renda fixa, 2 dos fundos e o CDI do ano); 15 com renda fixa; com fundos, mais o cadastro e as cotas. Era 13 antes do Início v5: a única nova é o CDI do ano. As contas gastam cerca de 0,1 s de CPU neste PC com 30 ativos e 1.500 lançamentos; no servidor de 0,1 CPU, espere perto de 1 s, além da rede. Não cresce com o número de ativos; cresce uma ida a cada 1.000 lançamentos ou proventos.

## 2. `GET /api/v1/notifications`

Junta todas as carteiras reais da pessoa. Sem parâmetro. 503 enquanto a migration não for aplicada: esconder o contador e mostrar "Avisos ainda não disponíveis".

Exemplo completo na seção 10.

`detail` são pedaços de uma frase, no formato que `<PersonalText>` já usa: `{ money }` e `{ units }` vêm separados para "Ocultar valores" funcionar.

| `kind` | Quando | Importância | `target.screen` |
|---|---|---|---|
| `order_answer` | ordem preparada em outro dia, sem resposta; várias viram um aviso | alta | `order` ou `orders` |
| `quantity_difference` | quantidade diferente da informada pela B3; várias viram um aviso | alta | `differences` |
| `maturity` | título vence em até 30 dias; de novo a 7 dias | média; alta na última semana | `fixed_income` |
| `payout_paid`, `payout_announced` | últimos 14 dias; mesmo ativo e dia, um aviso | média | `payouts` |
| `missing_rate` | papel sem taxa, que a pessoa pode informar; todos viram um aviso | média | `fixed_income` |
| `material_fact` | fato relevante nos últimos 14 dias; um aviso por empresa | média | `asset_news` |
| `out_of_range` | preço fora da faixa que venceu; só a mais recente do ativo | baixa | `asset` |
| `risk_change` | risco mudou e continua mudado | baixa | `asset` |
| `news` | manchete dos últimos 3 dias, no máximo 2 por dia (critério na seção 9) | baixa | `external` |
| `rule_change` | mudança de regra aprovada: **o site acrescenta** | média | `/mudancas/{id}` |

Ordem: importância, data, peso no que foi aplicado. Fora os de importância alta, no máximo 5 por dia e 20 ao todo; `omitted_count` conta o que ficou de fora.

**Mudança de regra.** Os textos aprovados existem só no pacote do site, e a API não os vê. `withRuleChange()`, em `web/app/utils/notifications.ts`, recebe a resposta, `ruleChanges` de `#build/mudancas` e as posições, e devolve a lista e a contagem finais. Rascunho nunca entra, porque o build o descarta. Hoje "já aberta" também é guardado no aparelho (`CHANGES_OPENED_KEY`); ao ligar o sino, use só a leitura da API.

**Idas ao banco:** 14 com uma carteira (leituras, carteiras, lançamentos, importações, ativos, proventos, ordens, documentos, manchetes, 2 de previsão e 3 da renda fixa), mais 1 com renda fixa (CDI) e mais 1 com Posição importada. Era 13 antes das manchetes. Chamar ao abrir o app e depois de marcar; não fazer consulta repetida: os dados mudam uma vez por dia.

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

**Meio da faixa (30/12/2026).** A faixa histórica de cada ativo fica em volta do preço de hoje e não repete a alta passada; medição em [B3-2](../ml/experiments.md). O meio da carteira é só o rendimento da renda fixa. Casos inventados com preços públicos, em 3 meses, limite de baixo / meio / limite de cima:

| Carteira | Antes | Depois |
|---|---|---|
| 35% WRLD11, 43% renda fixa a 11% ao ano, 22% fundo parado | +0,3 / +3,0 / +5,6% | −1,5 / +1,1 / +3,6% |
| 8 ações em partes iguais | −10,3 / +1,4 / +16,9% | −11,6 / 0,0 / +15,5% |
| 5 FIIs em partes iguais | −4,3 / +1,4 / +7,4% | −5,6 / 0,0 / +5,9% |
| 10% WRLD11, 90% renda fixa | +2,1 / +2,9 / +3,7% | +1,6 / +2,4 / +3,1% |

O limite de baixo de um ativo nunca é positivo; o da carteira só é quando a renda fixa rende mais do que o resto pode cair (com WRLD11, cerca de três quartos em renda fixa). A tela sabe pelo sinal de `whole.lower_pct`: se for zero ou mais em algum prazo, não escrever "Se cair".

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

- Marcados com `range_model` terminado em `outside-universe`. Não treinam nem comparam modelos.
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
- [x] Início v5: conta do ano, último pregão, meses antes da carteira, o que vai cair, manchetes e "Para ver agora"
- [x] Tela do Início e acabamento do sino (branch `feat/telas-inicio`)
- [ ] Outras telas

## 9. O que o Início v5 usa (branch `feat/dados-das-telas`)

O Início abre com **três chamadas**: `/portfolios`, `/portfolios/{id}/wealth` e `/notifications`. Os tipos estão em `web/app/types/openapi.d.ts`.

| Parte da tela | De onde vem | Regra |
|---|---|---|
| Valor grande | `total` | |
| "+R$ 6,83 no último pregão" | `day.change`, `day.change_pct`, `day.session_date` | A porcentagem é sobre a carteira toda. `day` nulo: a frase some. |
| O que mexeu no valor | `day.items` | Somam `day.change` no centavo. `change_pct` é do preço. Só bolsa. `without_close`: sem fechamento nesse pregão, fora da soma. É o fechamento gravado; com o preço do dia ligado, a tela usa `/quotes`. |
| Quanto rendeu em cada mês | `months[].earned` | Sempre um item por mês pedido. `exists: false` é mês antes da carteira: sem barra e sem número. "Sua carteira começou em…" vem de `started_on`. |
| Para onde pode ir | `months[].value`, `months[].contributions_total`, `projections[].whole` | "O que você colocou" é `contributions_total`: tudo que entrou menos o que saiu, desde o começo. `whole` já está na escala do total, com porcentagem sobre ele; o que não tem projeção entra parado. `whole` nulo ou lista vazia: gráfico sem faixa. |
| Vai cair na conta | `upcoming` | Proventos e vencimentos até um ano à frente. |
| 2026 em uma conta | `year` | `previous_value + contributions + earned − income = value`, no centavo. |
| "A 100% do CDI" | `year.cdi` | `difference` negativo: o CDI teria rendido mais. Nulo: a frase some. |
| Para ver agora | `see_now` de `/notifications` | Chaves de até 3 avisos de `items`, já em ordem. |
| Sino | `items` de `/notifications` | Três blocos: `see_now`, o resto, e "Nos jornais" (`kind: "news"`). |

**Quadradinho do aviso:** cor de `asset_class` (nula: neutra). Em `maturity` e `rule_change`, o dia de `event_date`; nos outros, `label`, que nunca vem vazio.

**`upcoming`:** `basis: "estimated"` → "vencimento, estimado". `basis: "current_value"` → a taxa não é conhecida: `amount` é o valor de hoje; escrever "vale R$ X hoje", nunca "vai cair". `tax`: `deducted` → "sem o imposto"; `unknown` → "antes do imposto".

**Manchete:** `title` é o texto do jornal, `source_name` é o nome dele e `target.url` é o link. Abrir em outra aba com `rel="noopener noreferrer"`, sempre como texto, nunca como HTML.

### Regras e decisões

- **"Para ver agora" sai dos avisos**, sem regra própria: ordem sem resposta, diferença com a B3, vencimento em até 30 dias, taxa a informar. Sobrando lugar, entra um ativo oscilando mais que o normal, o de maior peso, que sai depois de lido. O resto só sai quando é resolvido. Junta todas as carteiras reais; `target.portfolio_id` diz em qual abrir.
- **Manchetes.** Títulos parecidos (metade das palavras em comum, em até 24 horas) são um assunto só. Entra o assunto sobre um ativo da carteira se dois jornais o deram ou se o ativo é 10% ou mais do aplicado na bolsa. Em cada dia ficam dois: primeiro o que mais jornais deram, depois o de maior peso, depois o mais antigo. Valor e Valor Investe contam como um. Lista com mais de três empresas e texto de recomendação não entram.
- **Quem só tem ETF, fundos ou renda fixa** recebe assuntos do mercado todo, sempre com dois jornais: juros (Selic, Copom, CDI), imposto sobre investimentos e, para quem tem algo na bolsa, o Ibovespa. Só usa manchete já guardada; o coletor guarda as que citam ativo ou termo de `market_terms`, e uma sobre LCI sem nenhum desses termos não chega. Mudança de regra confirmada continua vindo de `rule_change`.
- **Comparação com o CDI.** Mesmo dinheiro, nos mesmos dias, sobre a carteira toda. O que sai da carteira sai também da comparação, **inclusive os proventos**: eles foram para a conta e não renderam aqui. Sem isso, o CDI teria mais dinheiro trabalhando e ganharia de graça. Se a pessoa tirou mais do que o CDI teria, a comparação fica em zero, sem juro negativo. Antes do imposto. Feriado bancário e o atraso de um dia do CDI valem centavos.
- **Proventos líquidos.** `income` já desconta o imposto do JCP e, na planilha da B3, é o valor creditado. `income_has_gross`: há provento sem regra de imposto conhecida (BDR), que entra bruto. Juro de título que cai na conta conta como retirada, não como provento.
- **Valor no vencimento:** o valor de hoje rende a taxa do papel até o fim, com o CDI parado onde está, menos o IR e o IOF estimados. É estimativa mesmo em papel prefixado.
- **`contributions_total`** não é `invested`: quem vendeu com lucro e reaplicou tem os dois diferentes.
- O contrato `OffExchangeBook` ganhou `flows()`, porque os dias exatos dos depósitos não saem de `history()`, e três campos opcionais em `OffExchangePosition`: `maturity_value`, `maturity_tax` e `needs_rate`.

**Segurança.** Nenhuma tabela nova. As leituras seguem com o token da pessoa e RLS; manchetes são públicas para quem entrou. O link vem de endereço `https` no site da própria fonte, conferido na coleta e no banco.

## 10. Exemplo completo do Início (inventado)

Carteira que começou em março, com ação, FII, ETF, LCI que vence em janeiro, CDB sem taxa e um fundo. Saiu do próprio código, então as contas fecham.

### `GET /api/v1/portfolios/{id}/wealth`

```json
{
  "portfolio_id": "11111111-1111-1111-1111-111111111111",
  "name": "Longo prazo",
  "total": 15206.35,
  "invested": 14039.0,
  "result": 1167.35,
  "result_pct": 8.32,
  "value_date": "2026-12-30",
  "oldest_value_date": "2026-06-10",
  "classes": [
    { "asset_class": "stock", "value": 5688.8, "weight_pct": 37.41, "invested": 4964.0, "result": 724.8, "result_pct": 14.6, "items_count": 1, "value_date": "2026-12-29",
      "oldest_value_date": "2026-12-29", "is_estimated": false },
    { "asset_class": "fixed_income", "value": 4176.7, "weight_pct": 27.47, "invested": 3900.0, "result": 276.7, "result_pct": 7.09, "items_count": 2,
      "value_date": "2026-12-30", "oldest_value_date": "2026-06-10", "is_estimated": true },
    { "asset_class": "etf", "value": 2099.25, "weight_pct": 13.81, "invested": 1965.0, "result": 134.25, "result_pct": 6.83, "items_count": 1, "value_date": "2026-12-29",
      "oldest_value_date": "2026-12-29", "is_estimated": false },
    { "asset_class": "fii", "value": 1986.2, "weight_pct": 13.06, "invested": 2010.0, "result": -23.8, "result_pct": -1.18, "items_count": 1, "value_date": "2026-12-29",
      "oldest_value_date": "2026-12-29", "is_estimated": false },
    { "asset_class": "fund", "value": 1255.4, "weight_pct": 8.26, "invested": 1200.0, "result": 55.4, "result_pct": 4.62, "items_count": 1, "value_date": "2026-12-28",
      "oldest_value_date": "2026-12-28", "is_estimated": false }
  ],
  "unavailable_classes": [],
  "incomplete": [{"key": "CDB0001", "name": "CDB Banco Teste", "asset_class": "fixed_income", "reason": "no_rate", "invested": 900.0}],
  "started_on": "2026-03-10",
  "months": [
    {"exists": false, "month": "2026-01", "until": "2026-01-31"},
    {"exists": false, "month": "2026-02", "until": "2026-02-28"},
    { "exists": true, "month": "2026-03", "until": "2026-03-31", "is_partial": false, "previous_value": 0.0, "value": 3897.0, "contributions": 3710.0, "result": 187.0,
      "income": 0.0, "earned": 187.0, "contributions_total": 3710.0, "has_informed_positions": false, "is_estimated": false },
    { "exists": true, "month": "2026-04", "until": "2026-04-30", "is_partial": false, "previous_value": 3897.0, "value": 6776.08, "contributions": 3000.0, "result": -120.92,
      "income": 0.0, "earned": -120.92, "contributions_total": 6710.0, "has_informed_positions": false, "is_estimated": false },
    { "exists": true, "month": "2026-05", "until": "2026-05-31", "is_partial": false, "previous_value": 6776.08, "value": 9073.38, "contributions": 2010.0, "result": 287.3,
      "income": 0.0, "earned": 287.3, "contributions_total": 8720.0, "has_informed_positions": false, "is_estimated": false },
    { "exists": true, "month": "2026-06", "until": "2026-06-30", "is_partial": false, "previous_value": 9073.38, "value": 9999.08, "contributions": 900.0, "result": 25.7,
      "income": 17.0, "earned": 42.7, "contributions_total": 9620.0, "has_informed_positions": false, "is_estimated": false },
    { "exists": true, "month": "2026-07", "until": "2026-07-31", "is_partial": false, "previous_value": 9999.08, "value": 9984.77, "contributions": 0.0, "result": -14.31,
      "income": 41.75, "earned": 27.44, "contributions_total": 9620.0, "has_informed_positions": false, "is_estimated": false },
    { "exists": true, "month": "2026-08", "until": "2026-08-31", "is_partial": false, "previous_value": 9984.77, "value": 12347.42, "contributions": 1965.0,
      "result": 397.65, "income": 17.0, "earned": 414.65, "contributions_total": 11585.0, "has_informed_positions": false, "is_estimated": false },
    { "exists": true, "month": "2026-09", "until": "2026-09-30", "is_partial": false, "previous_value": 12347.42, "value": 13370.66, "contributions": 1200.0,
      "result": -176.76, "income": 17.0, "earned": -159.76, "contributions_total": 12785.0, "has_informed_positions": false, "is_estimated": false },
    { "exists": true, "month": "2026-10", "until": "2026-10-31", "is_partial": false, "previous_value": 13370.66, "value": 14893.62, "contributions": 1254.0,
      "result": 268.96, "income": 17.0, "earned": 285.96, "contributions_total": 14039.0, "has_informed_positions": false, "is_estimated": false },
    { "exists": true, "month": "2026-11", "until": "2026-11-30", "is_partial": false, "previous_value": 14893.62, "value": 15216.26, "contributions": 0.0, "result": 322.64,
      "income": 17.0, "earned": 339.64, "contributions_total": 14039.0, "has_informed_positions": false, "is_estimated": false },
    { "exists": true, "month": "2026-12", "until": "2026-12-30", "is_partial": true, "previous_value": 15216.26, "value": 15206.35, "contributions": 0.0, "result": -9.91,
      "income": 17.0, "earned": 7.09, "contributions_total": 14039.0, "has_informed_positions": false, "is_estimated": false }
  ],
  "history_left_out": [],
  "day": {
    "session_date": "2026-12-29",
    "previous_date": "2026-12-28",
    "change": 71.25,
    "change_pct": 0.47,
    "items": [
      {"symbol": "EXEM3", "name": "Exemplo SA", "asset_class": "stock", "change": 72.8, "change_pct": 1.3},
      {"symbol": "TETF11", "name": "ETF Exemplo", "asset_class": "etf", "change": 8.25, "change_pct": 0.39},
      {"symbol": "EXEM11", "name": "Fundo Imobiliário Exemplo", "asset_class": "fii", "change": -9.8, "change_pct": -0.49}
    ],
    "without_close": []
  },
  "year": {
    "year": 2026,
    "start_date": "2026-03-10",
    "first_month": "2026-03",
    "previous_value": 0.0,
    "contributions": 14039.0,
    "earned": 1311.1,
    "income": 143.75,
    "value": 15206.35,
    "income_has_gross": false,
    "has_informed_positions": false,
    "is_estimated": false,
    "cdi": {"earned": 1170.13, "difference": 140.97, "until": "2026-12-30"}
  },
  "upcoming": [
    { "key": "EXEM11", "name": "Fundo Imobiliário Exemplo", "asset_class": "fii", "kind": "fii_income", "date": "2027-01-14", "amount": 17.0, "basis": "announced",
      "tax": "exempt" },
    { "key": "LCI0001", "name": "LCI Banco Exemplo", "asset_class": "fixed_income", "kind": "maturity", "date": "2027-01-22", "amount": 3301.56, "basis": "estimated",
      "tax": "exempt" },
    {"key": "EXEM3", "name": "Exemplo SA", "asset_class": "stock", "kind": "jcp", "date": "2027-01-29", "amount": 34.32, "basis": "announced", "tax": "deducted"}
  ],
  "projections": [
    { "horizon_months": 1, "horizon_sessions": 21, "target_date": "2027-01-29", "confidence_pct": 80, "covered_value": 13100.0, "covered_pct": 85.83,
      "represents_portfolio": true, "lower": 12400.0, "middle": 13100.0, "upper": 14000.0, "lower_change": -700.0, "middle_change": 0.0, "upper_change": 900.0,
      "lower_change_pct": -4.7, "middle_change_pct": 0.7, "upper_change_pct": 7.0,
      "whole": {"lower": 14596.0, "middle": 15300.0, "upper": 16115.0, "lower_pct": -4.0, "middle_pct": 0.6, "upper_pct": 6.0}, "uses_historical_ranges": true,
      "left_out": [
        {"key": "CDB0001", "name": "CDB Banco Teste", "asset_class": "fixed_income", "value": 900.0, "reason": "no_rate"},
        {"key": "00000000000100", "name": "Fundo de Crédito Exemplo", "asset_class": "fund", "value": 1255.4, "reason": "no_forecast"}
      ] },
    { "horizon_months": 3, "horizon_sessions": 63, "target_date": "2027-04-05", "confidence_pct": 80, "covered_value": 13100.0, "covered_pct": 85.83,
      "represents_portfolio": true, "lower": 12000.0, "middle": 13200.0, "upper": 14600.0, "lower_change": -1100.0, "middle_change": 100.0, "upper_change": 1500.0,
      "lower_change_pct": -7.9, "middle_change_pct": 1.1, "upper_change_pct": 12.1,
      "whole": {"lower": 14177.0, "middle": 15346.0, "upper": 16783.0, "lower_pct": -6.8, "middle_pct": 0.9, "upper_pct": 10.4}, "uses_historical_ranges": true,
      "left_out": [
        {"key": "CDB0001", "name": "CDB Banco Teste", "asset_class": "fixed_income", "value": 900.0, "reason": "no_rate"},
        {"key": "00000000000100", "name": "Fundo de Crédito Exemplo", "asset_class": "fund", "value": 1255.4, "reason": "no_forecast"}
      ] }
  ]
}
```

### `GET /api/v1/notifications`

```json
{
  "items": [
    { "key": "payout_announced:7f3cbbfe2ad3b44ee8e8864e", "kind": "payout_announced", "importance": "medium", "date": "2026-12-29", "event_date": "2027-01-14",
      "asset_class": "fii", "symbol": "EXEM11", "label": "EXEM11", "title": "EXEM11 anunciou rendimento", "detail": ["Você deve receber ", {"money": 17.0}, " em 14/01."],
      "source_name": null, "target": {"screen": "payouts", "symbol": null, "order_id": null, "portfolio_id": "11111111-1111-1111-1111-111111111111", "url": null},
      "is_read": false },
    { "key": "material_fact:2c624232cdd221771294dfbb", "kind": "material_fact", "importance": "medium", "date": "2026-12-28", "event_date": null, "asset_class": "fii",
      "symbol": "EXEM11", "label": "EXEM11", "title": "EXEM11 publicou um fato relevante",
      "detail": ["EXEM11 é 22% do que você aplicou na bolsa; o documento oficial conta o que muda."], "source_name": null,
      "target": {"screen": "asset_news", "symbol": "EXEM11", "order_id": null, "portfolio_id": null, "url": null}, "is_read": false },
    { "key": "maturity:d8326a7987596ffda9982d13", "kind": "maturity", "importance": "medium", "date": "2026-12-23", "event_date": "2027-01-22",
      "asset_class": "fixed_income", "symbol": null, "label": "22/01", "title": "LCI Banco Exemplo vence em 23 dias",
      "detail": ["Cerca de ", {"money": 3301.56}, " voltam para a sua conta, sem imposto de renda."], "source_name": null,
      "target": {"screen": "fixed_income", "symbol": null, "order_id": null, "portfolio_id": "11111111-1111-1111-1111-111111111111", "url": null}, "is_read": false },
    { "key": "missing_rate:3215f4a2574210ce48bfddeb", "kind": "missing_rate", "importance": "medium", "date": "2026-06-10", "event_date": null,
      "asset_class": "fixed_income", "symbol": null, "label": "Taxa", "title": "Falta a taxa de CDB Banco Teste",
      "detail": ["Ele conta pelo valor aplicado até você informar."], "source_name": null,
      "target": {"screen": "fixed_income", "symbol": null, "order_id": null, "portfolio_id": "11111111-1111-1111-1111-111111111111", "url": null}, "is_read": false },
    { "key": "news:6b86b273ff34fce19d6b804e", "kind": "news", "importance": "low", "date": "2026-12-29", "event_date": null, "asset_class": "stock", "symbol": "EXEM3",
      "label": "EXEM3", "title": "Exemplo SA amplia fábrica no Sul", "detail": ["EXEM3 é 56% do que você aplicou na bolsa."], "source_name": "InfoMoney",
      "target": {"screen": "external", "symbol": "EXEM3", "order_id": null, "portfolio_id": null, "url": "https://www.infomoney.com.br/1"}, "is_read": false },
    { "key": "risk_change:e0fc6602af62a9b292d30d84", "kind": "risk_change", "importance": "low", "date": "2026-12-28", "event_date": null, "asset_class": "stock",
      "symbol": "EXEM3", "label": "EXEM3", "title": "EXEM3 está oscilando mais que o normal",
      "detail": ["EXEM3 é 56% do que você aplicou na bolsa; o preço varia cerca de 2,6% por dia, e o costume é 1,9%."], "source_name": null,
      "target": {"screen": "asset", "symbol": "EXEM3", "order_id": null, "portfolio_id": null, "url": null}, "is_read": false },
    { "key": "news:d4735e3a265e16eee03f5971", "kind": "news", "importance": "low", "date": "2026-12-28", "event_date": null, "asset_class": null, "symbol": null,
      "label": "Juros", "title": "Copom mantém Selic em 15% ao ano", "detail": ["Os juros mudam quanto rendem a renda fixa e os fundos. Também saiu em Agência Brasil."],
      "source_name": "InfoMoney", "target": {"screen": "external", "symbol": null, "order_id": null, "portfolio_id": null, "url": "https://www.infomoney.com.br/2"},
      "is_read": false }
  ],
  "see_now": ["maturity:d8326a7987596ffda9982d13", "missing_rate:3215f4a2574210ce48bfddeb", "risk_change:e0fc6602af62a9b292d30d84"],
  "unread_count": 7,
  "omitted_count": 0,
  "read_rule_changes": []
}
```

## 11. Como o Início usa isto (branch `feat/telas-inicio`)

- **Chamadas ao abrir:** `/portfolios`, `/wealth`, `/notifications` e um `/summary`, que o sino já fazia para saber se uma mudança de regra pode afetar a carteira. O Início aproveita a mesma resposta. Depois dela vem um `/quotes`, para o preço do dia quando ele está ligado. `/freshness` só é chamada se passou um dia útil inteiro desde o último pregão.
- **"Para ver agora"** mostra o que `see_now` manda e, sobrando lugar, o que só o `/summary` sabe: vendas com prazo, código não reconhecido, desdobramento fora da carteira e carteira sem lançamento há 45 dias. Essas entram depois, para nenhum botão mudar de lugar.
- **Porcentagem do mês** (só com valores ocultos): `earned / (previous_value + depósitos do mês)`.
- **Curva da faixa:** passa exatamente por hoje, 1 mês e 3 meses. Entre eles, a largura cresce com a raiz do tempo; é só o traço, e a leitura mostra apenas os pontos da API.
- **Rótulos da faixa:** "Se cair" e "Se subir" só quando os números têm esses sinais em todos os prazos. Senão, "No pior caso provável" e "No melhor caso provável", com o aviso de que o valor pode sair da área e cair. Meio em zero vira "igual a hoje".
