# Desempenho e Risco com a carteira toda

31/12/2026 · Plano e imagens **aprovados pelo mantenedor em 31/12/2026**, com um ajuste (seção 7) · Branch `feat/desempenho-risco-completo` · ADRs [0008](../adr/0008-previsao-de-faixa-risco-e-forca-relativa.md), [0014](../adr/0014-renda-fixa-na-carteira.md) e [0015](../adr/0015-preco-atual-sem-gravar.md)

## Objetivo

As duas abas medem só a bolsa. Quem tem CDB e fundos vê o número de uma parte como se fosse o todo. Depois desta entrega:

- **Desempenho** responde: meu dinheiro rendeu mais do que teria rendido no CDI? De onde veio?
- **Risco** responde: de quem dependo, o que acontece se um banco quebrar, quando o dinheiro volta e quanto cai se a bolsa cair.

Bolsa é ação, ETF, FII e BDR. Cripto e carteira simulada ficam como estão. Todos os valores deste documento são inventados.

## 1. Decisões

| # | Decisão | Motivo |
|---|---|---|
| 1 | O rendimento é medido em **reais**, e a comparação usa **o mesmo dinheiro, nos mesmos dias**, no CDI e no Ibovespa | é a conta que o Início já faz. O método atual da aba pode dizer o contrário dele (seção 2) |
| 2 | Uma função só calcula o período. Início e Desempenho leem dela | dois números para a mesma coisa seriam um erro |
| 3 | A porcentagem é o rendimento dividido pelo **dinheiro que esteve rendendo, em média**, no período. Nunca ao ano | mesma base para carteira, CDI e Ibovespa: a ordem em reais e em % é sempre igual |
| 4 | Dinheiro cujo valor parou (sem taxa, sem índice, sem cota) sai do CDI e do Ibovespa no dia em que parou | senão, falta de dado vira "perdeu do CDI". Hoje o Início tem esse defeito |
| 5 | Parou mais da metade da carteira, ou há menos de 20 pregões: não há comparação, e a tela diz o que falta | regra igual à da projeção: metade |
| 6 | Tudo **antes do imposto**, dos dois lados, e a tela diz isso. Quem tem papel isento é avisado | não temos o imposto de tudo, e a comparação só é justa bruto com bruto |
| 7 | Risco da renda fixa é **de quem dependo, garantia e prazo**, não oscilação | o valor de um CDB no app segue a taxa: oscilação perto de zero não quer dizer risco zero |
| 8 | Rotas novas; as atuais não mudam | o site publicado continua certo enquanto o novo não sobe |
| 9 | **Sem migration** | emissor, vencimento, tipo, cotas e movimentos já estão no banco |

## 2. Por que não usar o cálculo atual

`/performance` encadeia o retorno de cada dia (retorno ponderado pelo tempo). Ele tira o efeito dos depósitos, mas dá o mesmo peso ao mês em que havia R$ 500 e ao mês em que havia R$ 50 mil. Serve para julgar um gestor. A pergunta da pessoa é outra: quanto o **meu** dinheiro rendeu.

`/wealth` já responde a isso no ano: `year.earned` e `year.cdi`, com `cdi_earnings()`. Se a aba usasse o outro método, uma tela diria "mais que o CDI" e a outra "menos".

Medimos com carteiras inventadas: 3.000 sorteios por caso, de 3 a 8 depósitos, bolsa com oscilação de 1,1% ao dia, CDI de 14% ao ano, renda fixa de 90% a 110% do CDI. A coluna conta só os casos em que os dois lados diferem do CDI por mais de 0,1 ponto.

| Bolsa na carteira | Período | Depósitos parecidos | Depósitos crescentes |
|---|---|---:|---:|
| 35% | 2 meses | 11,7% | 18,3% |
| 35% | 12 meses | 15,2% | 19,9% |
| 80% | 2 meses | 14,6% | 19,9% |
| 80% | 12 meses | 15,1% | 20,5% |

Ou seja, de 12% a 21% das carteiras têm os dois métodos em desacordo sobre ter ganhado do CDI. O tamanho exato depende dessas suposições; a existência da contradição, não.

| Fonte | O que diz | Uso aqui |
|---|---|---|
| [Fidelity Canada](https://www.fidelity.ca/en/investor-education/understanding-return) (lida) | ponderado pelo tempo: como foi o investimento. Ponderado pelo dinheiro: qual foi o **meu** retorno. No exemplo, três pessoas no mesmo fundo têm 10%, 19% e −15% | decisão 1 |
| [CFA Institute, resumo de 2017](https://rpc.cfainstitute.org/research/cfa-digest/2017/04/using-brinson-attribution-to-explain-the-differences-between-time-weighted-twr-and-money-weigh) (lido) | os dois podem ter até sinais diferentes | decisão 2 |
| [Public Market Equivalent](https://en.wikipedia.org/wiki/Public_Market_Equivalent), de Long e Nickels (1996; resumo na busca) | comparar um investimento com o índice aplicando os mesmos fluxos nos mesmos dias | a comparação |
| [GIPS, manual para gestoras](https://www.gipsstandards.org/wp-content/uploads/2021/04/gips-standards-handbook-firms.pdf) (trechos lidos no PDF) | período menor que um ano não pode ser anualizado; o cálculo diário exige preço confiável todo dia, e preço ruim em um subperíodo pode errar mais que o cálculo por média ponderada | decisão 3; renda fixa e fundo nem sempre têm valor do dia |

**Troca aceita:** a porcentagem não é a "rentabilidade" que as corretoras mostram, e pode diferir dela. A ajuda `?` explica em uma frase. O encadeamento diário continua existindo por dentro, só para achar a maior queda.

## 3. A conta

```
rendeu = valor no fim − valor no começo − o que entrou + o que saiu + proventos pagos
```

- **Entrou e saiu:** `flows()` de cada livro. Compra paga com venda do mesmo dia se anula.
- **Proventos:** no dia em que são pagos, como nos meses do Início. Eles foram para o banco, então saem também do CDI e do Ibovespa.
- **No CDI e no Ibovespa:** começa com o mesmo valor, recebe e perde o mesmo dinheiro nos mesmos dias. O CDI usa `log_growth`; o Ibovespa, o último fechamento conhecido em cada dia. Retirada maior que o saldo deixa zero, sem juro negativo, como já é.
- **Dinheiro médio:** valor no começo mais cada movimento vezes a fração do período que faltava (Dietz modificado). Em carteira que começou dentro do período, ele conta do dia do primeiro dinheiro: um depósito só de R$ 1.000 dá média de R$ 1.000. Se der zero ou menos, não há porcentagem, só reais.
- **Último ponto:** termina no total de `/wealth`. No ano, `earned` é igual a `year.earned`, no centavo.
- **Pontos do gráfico:** até 260, espalhados pelos pregões, sempre com o primeiro e o último. Este método não precisa de valor todo dia: com 40 papéis e 5 anos, o histórico da renda fixa gastou 0,09 s de CPU neste PC, contra 0,45 s dia a dia. No servidor grátis é bem mais lento.

### Dado incompleto

| Situação | Conta | Tela |
|---|---|---|
| CDB sem taxa | rende zero, porque não sabemos; o dinheiro dele sai da comparação no dia da aplicação | "ainda não tem taxa. Conta pelo valor aplicado e fica fora da comparação", com "Informar a taxa" |
| IPCA+, ou outro índice que não temos | igual, desde o último valor que a B3 informou | "O valor é de 30/12, o último que a B3 informou", sem pedir taxa |
| Papel sem taxa, com aplicação e um valor da B3 | o caminho entre os dois é liso, no ritmo que liga um ao outro. Depois do último valor, para | hoje o ganho de anos cai em um dia só e infla o mês da importação, também no Início |
| Fundo sem cota em alguns dias | vale a última cota. Até 10 dias é atraso normal; depois, conta como parado. Um buraco que já se fechou não conta: a cota seguinte trouxe todo o rendimento | "valor de 28/12", como hoje |
| Valor que a B3 informou há até 10 dias | ainda é atual, pela mesma regra dos fundos | sem aviso |
| Fundo sem a história completa | começa a contar no primeiro extrato | sem aviso novo; a ficha já explica |
| Ativo da bolsa sem preço | fora do valor e dos movimentos | nome em "Fora desta conta" |
| Posição informada, sem compra | começa a contar no dia informado, pelo preço do dia | "Você colocou" vira "Entrou na carteira" |
| Menos de 20 pregões | sem comparação | "Ainda é cedo para comparar", com a conta em reais |
| De 1 a 6 meses | compara | "São só 2 meses de história: essa diferença ainda diz pouco." |
| Tabela de uma classe ausente | o resto continua | faixa de "uma parte falhou" do Design.md, seção 9 |

**Mudança no Início:** a frase do CDI passa a seguir a decisão 4, então o número dela muda para quem tem papel parado. As barras dos meses mudam para quem importou um papel sem taxa com valor da B3. São correções; o texto não muda.

**No Início**, a frase do CDI também some quando mais da metade da carteira está parada (decisão 5). A regra dos 20 pregões vale só para a aba: no Início ela apagaria a frase em todo janeiro.

**Limites aceitos:** papel vencido e não resgatado para de render, e o CDI não. Papel sem taxa que já foi resgatado com ganho entra em "rendeu" e não no CDI. Na maioria dos casos a taxa sai do próprio resgate (ADR-0014, item 4).

### Imposto

A tela diz: "Tudo antes do imposto de renda, inclusive o CDI". Quem tem papel isento lê também "suas LCI e LCA não pagam esse imposto". Não mostramos líquido: a venda em bolsa depende do limite mensal e de prejuízo anterior, e o app nunca diz o valor a pagar. O imposto de cada papel continua na ficha dele.

IPCA não entra como comparação: é reservado ao mantenedor. Ibovespa só aparece para quem teve bolsa no período.

## 4. Risco: o que mostrar por classe

| Classe | Pergunta | De onde sai |
|---|---|---|
| CDB, RDB, LC, LCI, LCA, LCD | que banco é, passa do limite do FGC, quando vence | `issuer`, `kind`, `maturity_date` |
| LIG, LF, CRI, CRA, debênture | quem deve, quando vence; fora do FGC | idem |
| Tesouro | governo federal; dá para vender antes, pelo preço do dia | `kind`, nome |
| Ação, BDR, FII | quanto pesa cada empresa ou fundo imobiliário; quanto cai com o Ibovespa | preços e cadastro |
| ETF | quanto cai com o Ibovespa | preços |
| Fundo | quanto cai com o Ibovespa, com 60 cotas ou mais | `fund_quotes` |

**O que não temos, e por isso não aparece:** prazo de resgate do fundo; quais bancos são do mesmo grupo; se um CDB deixa resgatar antes (a coluna `liquidity` existe, mas a B3 não informa e a tela não pergunta); valor de mercado do Tesouro e da LIG; nota de crédito do banco; o que o FGC já pagou à pessoa.

### De quem depende o seu dinheiro

- Soma por quem precisa pagar: banco, governo, empresa (ações da mesma empresa juntas, pelo CNPJ) ou fundo imobiliário. Até 6 linhas; o resto em uma frase.
- Banco é agrupado pelo nome sem acento, caixa e "S.A.". CDB e ação do mesmo banco não se juntam, porque não há ligação segura entre o nome da B3 e o cadastro.
- ETFs e fundos ficam fora da lista, com o peso dito: cada um reúne muitos papéis.
- Emissor desconhecido vira "Banco não informado", sempre por último, e não ganha o título da tela.

### Se um banco quebrar

Conferido em 31/12/2026 no [Regulamento do FGC](https://fgc.org.br/documents/d/asset-library-52554/regulamento-fgc), Anexo II da Resolução CMN 4.222/2013, já com as mudanças da Resolução 5.279, de 22/01/2026:

| Regra | Onde |
|---|---|
| **R$ 250 mil** por pessoa, por instituição **ou conglomerado** | art. 2º, § 2º |
| **R$ 1 milhão** no total a cada quatro anos | art. 2º, § 3º |
| Cobre depósito a prazo (CDB, RDB), LC, LCI, LCA, LCD, conta e poupança | art. 2º, I a X |
| Não cobre cota de fundo nem o que o fundo tem | art. 2º, § 1º, V |
| Conta conjunta divide o limite entre os titulares | art. 2º, § 4º, V |
| O saldo é o que foi aplicado mais os juros, até o dia da intervenção | [material do FGC de dezembro de 2025](https://fgc.org.br/documents/d/guest/material-para-corretoras_versao-dezembro2025), perguntas e respostas |
| LIG fica fora | mesmo material |

- Três linhas: com garantia, garantido pelo governo e fora do FGC. Linha zerada some.
- Banco acima de R$ 200 mil ganha linha própria: "Banco Serrano: R$ 231 mil, perto do limite de R$ 250 mil" ou "R$ 12 mil passam do limite". Só fato, nunca "tire" ou "diversifique".
- Soma coberta acima de R$ 1 milhão: uma frase com o teto de quatro anos.
- Papel sem taxa conta pelo aplicado, que é menos do que vale: a frase vira "pelo valor aplicado".
- Limites e data da conferência ficam em um arquivo só no servidor, com o link. A tela nunca escreve R$ 250 mil por conta própria.
- Conta corrente e poupança também usam o limite e o app não as vê. Vai na ajuda `?`.
- [Consulta dos grupos](https://fgc.org.br/instituicoes-associadas-e-conglomerados): só link. A página não oferece arquivo.

### Quando o dinheiro pode voltar

| Linha | Entra |
|---|---|
| **Já** | bolsa e Tesouro. O Tesouro Nacional [recompra os títulos todo dia](https://www.b3.com.br/pt_br/produtos-e-servicos/tesouro-direto/informacoes-tecnicas.htm), pelo preço de mercado. Renda+ e Educa+ têm [60 dias de carência](https://borainvestir.b3.com.br/tipos-de-investimentos/renda-fixa/tesouro-direto/como-analisar-a-liquidez-dos-diferentes-titulos-do-tesouro-direto/): até lá, entram no ano do vencimento |
| **2027, 2028…** | cada papel no ano em que vence. Mais de 4 anos: os 3 primeiros e "2030 em diante". Vencido e não resgatado: "Venceu" |
| **Fundos** | "O prazo está no regulamento" |
| **Sem data** | papel sem vencimento conhecido |

Vale o valor de hoje. As linhas somam o total da carteira.

### Se a bolsa cair

- **Se o Ibovespa cair 10%:** conta atual (`beta` de 12 meses com os pesos de hoje), sobre bolsa e fundos com 60 cotas ou mais, em reais e em % **da carteira toda**. Renda fixa entra parada, e a frase diz. Vale para carteira nova, porque usa o passado dos preços, não o da pessoa.
- **Maior queda em 12 meses:** da carteira real, com depósitos descontados. Só com 60 pregões de história: a maior queda [depende do tamanho do período](https://blogs.cfainstitute.org/blog/2013/02/12/sculpting-investment-portfolios-maximum-drawdown-and-optimal-portfolio-strategy/) (Magdon-Ismail e Atiya), e em dois meses quase sempre parece pequena. O valor em reais é uma queda igual sobre o total de hoje.
- Os dois arredondam para dois algarismos, com `approximate`.

**Sai da tela atual:** "Se ITUB4 cair 10%" (é o peso dividido por dez), "Em um dia comum" (não ajuda quem investe para anos), "Peso por tipo" (já está em O que tenho). "Peso por setor" vira uma frase, só com 5 ou mais papéis na bolsa.

## 5. API

Rotas novas, no serviço de patrimônio. `/performance` e `/risk` ficam iguais até o site novo estar no ar e saem no último passo. 404: carteira não encontrada. 409: simulada. 503: tabelas da carteira ausentes.

### `GET /api/v1/portfolios/{id}/wealth/performance?period=ytd`

`period`: `6m`, `ytd`, `12m` ou `all`, como hoje.

```json
{
  "portfolio_id": "11111111-1111-1111-1111-111111111111",
  "period": "ytd",
  "periods": ["6m", "ytd", "12m", "all"],
  "start_date": "2025-12-31",
  "until": "2026-12-30",
  "account": {"previous_value": 59700.14, "contributions": 18000.0, "earned": 10204.0, "income": 1534.0, "value": 86370.14},
  "classes": [
    {"asset_class": "stock", "earned": 3839.0, "earned_pct": 26.8},
    {"asset_class": "fixed_income", "earned": 3104.0, "earned_pct": 14.7}
  ],
  "comparison": {
    "covered_pct": 94.2,
    "average_capital": 63383.0,
    "portfolio": {"earned": 10204.0, "earned_pct": 16.1},
    "cdi": {"earned": 9274.07, "earned_pct": 14.6},
    "ibov": {"earned": 4543.65, "earned_pct": 7.2},
    "points": [{"date": "2025-12-31", "portfolio": 0.0, "cdi": 0.0, "ibov": 0.0}]
  },
  "no_comparison_reason": null,
  "idle": [{"key": "LIG0001", "name": "LIG Banco Serrano", "asset_class": "fixed_income", "value": 5000.0, "since": "2026-02-10", "reason": "no_rate"}],
  "tax_free_kinds": ["lci"],
  "left_out": [],
  "unavailable_classes": [],
  "has_informed_positions": false,
  "income_has_gross": false,
  "is_estimated": false
}
```

- `account`: `previous_value + contributions + earned − income = value`, no centavo. `classes` soma `earned`, com a sobra na maior (`to_cents`).
- `periods`: só os que mudam alguma coisa. Carteira de dois meses recebe `["all"]`, e a tela não mostra o seletor. Pedir um período maior que a história devolve `period: "all"`.
- Carteira vazia: `account` nulo. Sem dinheiro no período: `comparison` e o motivo nulos.
- `comparison` nulo traz `no_comparison_reason`: `idle_money`, `short_history`, `no_prices` ou `no_cdi`. `ibov` nulo: não houve bolsa no período, ou falta o índice.
- `points` em reais. A porcentagem de cada ponto é o valor sobre `average_capital`; se ele for nulo, o gráfico fica em reais.
- `idle[].reason`: `no_rate`, `no_index`, `no_quota` ou `old_value`.

### `GET /api/v1/portfolios/{id}/wealth/risk`

```json
{
  "portfolio_id": "11111111-1111-1111-1111-111111111111",
  "total": 86370.14,
  "dependence": {
    "items": [
      {"name": "Banco Serrano", "kind": "bank", "asset_class": "fixed_income", "value": 18486.2, "weight_pct": 21.4, "papers": ["CDB", "LIG"]},
      {"name": "Itaú Unibanco", "kind": "company", "asset_class": "stock", "value": 7684.0, "weight_pct": 8.9, "papers": ["ITUB4"]}
    ],
    "unknown_issuer": null,
    "spread": {"value": 20725.07, "weight_pct": 24.0, "names": ["BOVA11", "IVVB11", "Litoral Crédito Privado", "Serra Azul Multimercado"]},
    "top_sector": {"sector": "Bancos", "exchange_weight_pct": 18.6}
  },
  "guarantee": {
    "limit": 250000.0, "ceiling": 1000000.0, "checked_on": "2026-12-31",
    "covered": {"value": 22127.97, "papers": [{"name": "CDB Banco Serrano", "label": "CDB", "date": "2027-06-14"}, {"name": "LCI Banco Litoral", "label": "LCI", "date": "2027-01-22"}]},
    "government": {"value": 6248.9, "papers": [{"name": "Tesouro IPCA+ 2035", "label": "Tesouro IPCA+ 2035", "date": "2035-05-15"}]},
    "outside": {"value": 5000.0, "papers": [{"name": "LIG Banco Serrano", "label": "LIG", "date": "2028-03-10"}]},
    "banks_count": 2, "near_limit": [], "is_above_ceiling": false, "has_unknown_bank": false, "has_value_at_cost": false
  },
  "schedule": [
    {"when": "now", "year": null, "value": 47495.34, "papers": []},
    {"when": "year", "year": 2027, "value": 22127.97, "papers": [{"name": "LCI Banco Litoral", "label": "LCI", "date": "2027-01-22"}, {"name": "CDB Banco Serrano", "label": "CDB", "date": "2027-06-14"}]},
    {"when": "fund_rules", "year": null, "value": 11746.83, "papers": []}
  ],
  "market": {
    "ibov_drop": {"change": -2650.0, "change_pct": -3.1, "left_out": []},
    "max_fall": {"change": -2070.0, "change_pct": -2.4, "start_date": "2026-06-04", "end_date": "2026-06-26", "to_recover_pct": 0.0},
    "sessions_missing": 0
  },
  "unavailable_classes": []
}
```

- `items` vem inteiro e em ordem; a tela corta em 6. `kind`: `bank`, `government`, `company` ou `real_estate_fund`. `papers` repete o rótulo de cada papel, para a tela dizer "3 CDBs".
- Papel é `{name, label, date}` em toda a resposta, e não só o nome: a tela escreve "3 CDBs, LCI e LCA" sem cortar texto. `now` também traz os nomes, para "BOVA11 e Tesouro Selic 2029".
- `near_limit`: `{name, value, excess, has_value_at_cost}`. `left_out` do Ibovespa: `{name, asset_class}`.
- `when`: `now`, `overdue`, `year`, `later`, `fund_rules`, `unknown`. `schedule` soma `total`.
- `guarantee` nulo: não há renda fixa. `covered`, `government` e `outside` nulos quando vazios.
- `ibov_drop` nulo: nada na bolsa ou menos de 60 pregões. `change_pct` pode ser positivo. `sessions_missing`: quantos pregões faltam para a maior queda.
- `other` (tipo de papel não reconhecido) entra em `outside`, com o nome.

**Medido** em 31/12/2026 neste PC, com carteira inventada de 40 itens (20 da bolsa, 18 papéis, 2 fundos), 5 anos, 400 compras e 180 aplicações, contra um banco de mentira em memória. A rede e o servidor grátis ficam de fora.

| Rota | CPU | Consultas |
|---|---:|---:|
| `/wealth` | 94 ms | 19 |
| `/wealth/performance`, no ano | 344 ms | 19 |
| `/wealth/performance`, tudo | 312 ms | 21 |
| `/wealth/risk` | 359 ms | 18 |
| `/performance`, tudo (antiga) | 172 ms | 10 |
| `/risk` (antiga) | 78 ms | 8 |

O que mais pesa é o valor diário de cada aplicação de renda fixa. Se ficar lento no ar, `_MAX_POINTS` é o primeiro botão. Nenhum dado novo é gravado, e tudo é lido com o token da pessoa e RLS.

## 6. Onde mexer

| Módulo | Muda |
|---|---|
| `portfolio/off_exchange.py` | `idle()`: dia e valor do dinheiro que parou. `unit_prices(start)`: preço diário de uma unidade, por papel; vazio na renda fixa, cotas nos fundos. Em `OffExchangePosition`, com valor padrão: `issuer`, `guarantee` (`fgc`, `government`, `none`), `sellable_from` |
| `portfolio/fixed_income.py` | cumpre o contrato; caminho liso entre dois valores conhecidos, com o `_solve` que já existe. Só ele sabe o que é cada tipo de papel |
| `portfolio/funds.py` | cumpre o contrato |
| `portfolio/wealth.py` | `cdi_earnings` vira `same_money(start_value, moves, growth, days)`, que devolve o rendimento em cada dia e serve para CDI e Ibovespa; `period_account()`; `average_capital()` |
| `portfolio/exposure.py`, novo | `dependence`, `guarantee`, `schedule`: funções puras sobre as posições |
| `portfolio/deposit_guarantee.py`, novo | os dois limites, a data e a fonte |
| `services/wealth_reading.py`, `wealth_performance.py`, `wealth_risk.py` e `wealth_projection.py`, novos | uma leitura da carteira para as três telas; conta e comparação; risco; projeção, que saiu do serviço. `wealth_service.py` só junta |

`PortfolioService` continua dono da bolsa. O serviço de patrimônio lê dele por `reading()`, que passa a aceitar "desde o começo". `insights_service.py` é a leitura do dia por IA e não entra aqui.

## 7. Tela

Protótipos em [`prototypes/v5/desempenho-risco/`](../design/prototypes/v5/desempenho-risco/); `node docs/design/prototypes/v5/src/build.mjs desempenho-risco` refaz.

| Tela | Desempenho | Risco |
|---|---|---|
| 1440 | [claro](../design/mockups/v5/desempenho-risco/desempenho.png) · [escuro](../design/mockups/v5/desempenho-risco/desempenho-escuro.png) | [claro](../design/mockups/v5/desempenho-risco/risco.png) · [escuro](../design/mockups/v5/desempenho-risco/risco-escuro.png) |
| **Carteira pequena** | [1440](../design/mockups/v5/desempenho-risco/desempenho-pequena.png) · [390](../design/mockups/v5/desempenho-risco/desempenho-pequena-celular.png) | [1440](../design/mockups/v5/desempenho-risco/risco-pequena.png) · [390](../design/mockups/v5/desempenho-risco/risco-pequena-celular.png) |
| 390 | [celular](../design/mockups/v5/desempenho-risco/desempenho-celular.png) | [celular](../design/mockups/v5/desempenho-risco/risco-celular.png) |
| 1920 | [monitor](../design/mockups/v5/desempenho-risco/desempenho-1920.png) | [monitor](../design/mockups/v5/desempenho-risco/risco-1920.png) |
| Faltam dados | [só a Movimentação enviada](../design/mockups/v5/desempenho-risco/desempenho-faltando.png) | [idem](../design/mockups/v5/desempenho-risco/risco-faltando.png) |

**O que muda no visual aprovado:** os três valores sobem para cima do gráfico, em reais e %, e fazem o papel da legenda; a tabela ao lado acompanha o período; no Risco, quatro blocos no lugar de três. Cores, letras e componentes são os mesmos.

**Ajuste pedido na aprovação:** na aba Desempenho, a linha embaixo do total fica sem a porcentagem: "+R$ 85,06 desde que você comprou." Ela divide pelo que foi pago, e o gráfico, pelo dinheiro médio: os mesmos reais apareciam com +0,8% em cima e +1,1% embaixo. As outras abas continuam com ela. As imagens desta aba ainda mostram a porcentagem.

**Regras**

- O título usa `comparisonSentence` com as porcentagens novas. Verde e vermelho só no número da pessoa; CDI e Ibovespa ficam neutros.
- "De onde veio esse rendimento": faixa embaixo; com até 3 tipos, lista ao lado do gráfico. Do maior para o menor. Classe toda parada: "Sem dado".
- "O ano em reais" vira "6 meses em reais", "12 meses em reais" ou "Desde 03/11/2026, em reais". Linha com valor zero some, menos "Rendeu".
- "Enviar a Posição" é o botão principal quando falta taxa de papel de banco e a Posição nunca foi enviada; senão, "Informar as taxas".
- Valores ocultos: as porcentagens ficam, e o gráfico já é em %.
- Gráfico: o traço, o balão, as setas e "Ver como tabela" que já existem. A tabela mostra reais e %.
- Risco no celular: de quem depende, se um banco quebrar, quando volta, se a bolsa cair.
- Bloco sem conteúdo some: sem renda fixa, some "Se um banco quebrar"; sem bolsa nem fundo com cotas, "Se a bolsa cair".
- Tudo em uma ação ou um banco só: "Todo o seu dinheiro depende de {nome}".

**Ajudas `?`**

| Onde | Texto |
|---|---|
| CDI | CDI é a referência da renda fixa. |
| Porcentagem | Rendimento dividido pelo dinheiro que esteve aplicado, em média, no período. Pode ser diferente da rentabilidade que a corretora mostra. |
| FGC | Fundo mantido pelos bancos que devolve o dinheiro se um deles quebrar. Conta corrente e poupança no mesmo banco usam o mesmo limite. |

**Verificado nos protótipos:** as 14 imagens vistas uma a uma; axe, regras A e AA, sem falhas nos dois temas; sem rolagem lateral em 390, 1440 e 1920. As somas fecham: a conta do período, os tipos com "Rendeu" e os prazos com o total. A comparação sai das mesmas fórmulas deste plano. As barras claras de FII e ação têm menos de 3:1 contra o branco, como na v5 aprovada: por isso cada uma tem nome e valor em texto.

O CDI destas imagens foi calculado. O do Início aprovado (R$ 11.048) tinha sido inventado à mão, por isso os dois mockups não batem.

## 8. Testes

**Back**

- `same_money` com crescimento do CDI dá o mesmo que `cdi_earnings` nos casos atuais; com índice, conferido à mão com dois depósitos.
- Depósito grande no meio não muda "rendeu". Tirar tudo e voltar também não.
- Carteira que rende 100% do CDI dá diferença zero, com qualquer sequência de depósitos (teste por sorteio).
- `account` fecha no centavo nos quatro períodos; `ytd.earned` é igual a `wealth.year.earned`, e o CDI também; `classes` soma `earned`.
- A ordem entre carteira, CDI e Ibovespa é a mesma em reais e em porcentagem (sorteio).
- Papel sem taxa: igual a não ter o papel, nos dois lados. Informar a taxa o traz de volta.
- Papel com aplicação e valor da B3 sem taxa: caminho liso, sem salto, e parado depois.
- Fundo com buraco de 3 dias e de 15 dias; fundo sem cota nenhuma.
- FGC: soma por banco com nomes escritos de formas diferentes; LIG, LF, CRI, CRA e debênture fora; R$ 249.999,99, R$ 250.000 e R$ 250.000,01; teto de R$ 1 milhão; banco desconhecido.
- Prazos somam o total, com papel vencido, sem data, Renda+ em carência e mais de 4 anos.
- Dois meses de história: `periods` é `["all"]`, compara, sem maior queda, com `ibov_drop`.
- Tabela de renda fixa ou de fundos ausente: as rotas respondem, com `unavailable_classes`. Simulada: 409. Vazia: 200, sem comparação.
- `/performance`, `/risk` e `/summary` respondem o mesmo de antes.

**Front:** funções puras (títulos, períodos, frases, corte em 6, cortes de linha zerada); um cenário Playwright por aba com a carteira pequena e um com dados faltando; axe; comparação com as imagens em 1440, 390 e 1920.

## 9. Tarefas, na ordem

Cada linha é um commit pequeno. Back em um PR, front em outro: **o front só entra depois que a API nova responder em produção.**

**Back**

- [x] 1. ADR 0016: rendimento pelo mesmo dinheiro, nos mesmos dias (seções 1 e 2)
- [x] 2. `same_money` no lugar de `cdi_earnings`, sem mudar número nenhum
- [x] 3. Caminho liso entre dois valores conhecidos na renda fixa
- [x] 4. `idle()` nos dois livros, e o CDI do Início passa a descontá-lo
- [x] 5. `period_account` e `average_capital`; `year` de `/wealth` passa a usar `period_account`
- [x] 6. Resultado por classe no período
- [x] 7. Rota `/wealth/performance` com schema e OpenAPI
- [x] 8. `issuer`, `guarantee` e `sellable_from` nas posições; limites do FGC
- [x] 9. `exposure.py`: de quem depende, garantia e prazos
- [x] 10. `unit_prices` dos fundos; queda com o Ibovespa e maior queda da carteira toda
- [x] 11. Rota `/wealth/risk` com schema e OpenAPI; medir idas ao banco e tempo

**Front**

- [ ] 12. Leituras e textos das duas abas, com testes
- [ ] 13. Aba Desempenho: valores, gráfico, conta e tipos
- [ ] 14. Aba Desempenho: carteira nova e dados faltando
- [ ] 15. Aba Risco: os quatro blocos
- [ ] 16. Aba Risco: dados faltando; tabela de comparação em texto
- [ ] 17. Playwright, axe e fotos; `Design.md` (seções 7, 10 e 12) e `componentes-v5.md`

**Fechamento**

- [ ] 18. Com o site novo no ar: tirar `/performance`, `/risk` e o que só eles usavam; texto de `ROADMAP.md`

## 10. Aceite

- [x] Imagens aprovadas pelo mantenedor
- [x] Início e Desempenho mostram o mesmo rendimento e o mesmo CDI no ano
- [ ] Carteira com 1 ETF, 1 fundo e 7 papéis em dois meses fica igual à imagem
- [x] Nenhuma migration
- [ ] Nenhum texto diz o que fazer com o dinheiro

## 11. Depende do mantenedor

1. Aprovar as imagens.
2. Aceitar a troca do método (seção 2): a porcentagem da aba deixa de ser a rentabilidade diária encadeada.
3. Aceitar a saída de "Se ITUB4 cair 10%", "Em um dia comum", "Peso por tipo" e das barras por setor.
4. Opcional, fora deste plano: perguntar na ficha do papel "dá para resgatar antes?". O campo já existe no banco e na API, e deixaria "Quando o dinheiro pode voltar" mais certo.

## 12. Não verificado

- Tempo de resposta no servidor grátis.
- Se os nomes de banco da planilha se agrupam bem com arquivos reais de várias corretoras.
- Leitor de tela, zoom de 200% e pessoas reais.
- Os textos legais do imposto vêm do ADR 0014; não foram relidos.
