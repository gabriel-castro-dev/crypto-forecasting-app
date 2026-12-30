# Fase 6 — Mudanças e ajuda de imposto

Plano de 30/12/2026, **aguardando aprovação** · Etapas: plano, **design**, back-end, front-end, fechamento · Depende da fase 3

Textos para revisar: [rascunhos dos avisos](2026-12-30-fase-6-avisos.md).

## Objetivo

1. **Mudanças:** a pessoa entende, em linguagem simples, uma regra nova que mexe com os investimentos dela.
2. **Vendas e imposto:** ela vê quanto vendeu no mês, como isso se compara ao limite de R$ 20 mil em ações e que prejuízo tem acumulado.

O app mostra a regra geral e os números da própria pessoa. Não calcula imposto a pagar, não emite DARF, não preenche declaração e não diz o que ela deve fazer com a carteira.

## Decisões propostas

| Decisão | Motivo |
|---|---|
| **Avisos são arquivos no repositório.** Aprovar é fazer o merge | ver a comparação abaixo |
| Um JSON por aviso em `web/app/content/mudancas/`, lido no build | sem banco, sem rota e sem biblioteca nova; abre mesmo com a API dormindo |
| **Nenhuma migration nesta fase** | vendas e prejuízo saem dos lançamentos da fase 3 |
| Mostrar resultado e prejuízo, mas **não o valor do imposto** | faltam imposto já retido, day trade e prejuízo antigo; o número sairia errado com cara de certo. O ReVar faz essa conta |
| Venda que não dá para calcular é listada com o motivo | nunca somar zero em silêncio |
| A coleta de novidades abre uma issue; a IA escreve depois, em PR | nenhuma chave nova e nada publicado sozinho |

### Onde os avisos vivem

| | Arquivos e PR | Tabela e tela de administração |
|---|---|---|
| Aprovação | merge, com histórico e comparação prontos | botão, papel de administrador e registro a construir |
| Banco e segurança | nada | tabela, RLS, rotas de escrita |
| Custo de manter | um arquivo por aviso | mais uma tela |
| Publicar | cerca de um build da Vercel | na hora |
| Corrigir | outro PR | editar |

Escolha: **arquivos**. São poucos avisos por ano e só uma pessoa aprova. Rever se outra pessoa, sem GitHub, precisar publicar.

Os rascunhos no repositório público são visíveis. Não é problema: o conteúdo é público e está marcado como rascunho.

## Regras de imposto da pessoa física

Tudo acessado em **30/12/2026**. "P&R" é o [Perguntas e Respostas IRPF 2026](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf), da Receita. A IN RFB 1.585/2015 foi lida em [cópia](https://www.normaslegais.com.br/legislacao/instrucao-normativa-1585-2015.htm), porque o [site de normas](https://normas.receita.fazenda.gov.br/) não abriu no nosso leitor; a cópia pode não ter todas as alterações.

### Vendas

| Ativo | Isenção | Alíquota comum | Day trade | Fonte |
|---|---|---|---|---|
| Ações | ganho isento se as vendas de ações no mês somarem até R$ 20 mil | 15% | 20%, sem isenção | [Lei 11.033/2004, arts. 2º e 3º, I](https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm); P&R 706 e 707 |
| ETF de ações | não há | 15% | 20% | P&R 706 e 707; [Receita, isenções](https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/bolsa-de-valores-1/isencoes) |
| BDR | não há: a isenção só cita ações (leitura nossa) | 15% | 20% | [Receita, bolsa](https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/bolsa-de-valores-1); IN 1.585, arts. 56 e 59 |
| FII | não há | 20% | 20% | [Receita, fundos](https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/fundos-de-investimento-no-brasil); IN 1.585, art. 37 |
| Cripto em instituição no Brasil | ganho isento se as vendas de todas as criptos no mês somarem até R$ 35 mil | 15% a 22,5%, conforme o ganho | igual | P&R 653; [Lei 9.250/1995, art. 22](https://www.planalto.gov.br/ccivil_03/leis/l9250.htm) |
| Cripto em instituição no exterior | não há | vai na declaração anual, com as aplicações no exterior | igual | P&R 653, item 1; [Lei 14.754/2023, arts. 3º e 4º](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/L14754.htm) |

- O limite de R$ 20 mil é sobre o **valor vendido**, não sobre o lucro. Passou do limite, todo o ganho do mês em ações é tributado, não só o excedente.
- ETF de renda fixa segue outra regra (IN 1.585, art. 28).
- Trocar uma cripto por outra conta como venda (P&R 653).
- Custo é a média ponderada, somando corretoras; taxas entram no custo da compra e saem do valor da venda (P&R 708, 719 e 720).

### Prejuízo

| Prejuízo em | Compensa com | Fonte |
|---|---|---|
| Ações, ETF de ações e BDR, operação comum | ganho comum entre eles, no mesmo mês ou depois | P&R 709; IN 1.585, art. 64 |
| FII | só ganho em FII | IN 1.585, art. 37, § 2º |
| Day trade | só ganho em day trade | P&R 709 |
| Venda fora de bolsa | não compensa com bolsa | P&R 717 |

- Não volta para meses anteriores (P&R 710) e não vence, desde que informado na declaração (P&R 711).
- Prejuízo de mês com vendas até R$ 20 mil também pode ser usado, se for informado (IN 1.585, art. 59, § 1º).
- Cripto no Brasil é ganho de capital. Não achamos na P&R permissão para compensar prejuízo; fica fora desta fase.

### Prazo e pagamento

- Bolsa: até o último dia útil do mês seguinte ao do ganho, DARF código 6015 ([Receita](https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/bolsa-de-valores-1/calculo-e-pagamento-do-imposto)). Cripto no Brasil: mesmo prazo, código 4600 (P&R 653).
- DARF abaixo de R$ 10 não é aceito: o valor se acumula com os meses seguintes, no mesmo código. Atraso: multa de 0,33% ao dia, até 20%, mais juros ([Lei 9.430/1996, arts. 61 e 68](https://www.planalto.gov.br/ccivil_03/leis/l9430.htm)).
- Retido pela corretora, e descontável: 0,005% da venda comum e 1% do ganho em day trade ([Receita, retenções](https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/bolsa-de-valores-1/retencoes)).

### Proventos

As regras já estão na seção 8 do `Design.md` e em `server/app/services/payout_tax.py`: JCP com 17,5% desde 01/01/2026, dividendo com 10% acima de R$ 50 mil no mês por empresa, FII isento nas condições da lei. Esta fase não muda nada nelas. Fontes nos avisos 3 e 4.

### O que mudou há pouco

| Mudança | Vale desde | Aviso |
|---|---|---|
| JCP de 15% para 17,5% (LC 224/2025) | 01/01/2026 | 3 |
| Dividendo acima de R$ 50 mil e imposto mínimo (Lei 15.270/2025) | 01/01/2026 | 4 e 5 |
| DeCripto (IN RFB 2.291/2025) | 01/07/2026 | 6 |
| LCI, LCA, CRI, CRA e LIG (Lei 15.588/2026) | 01/01/2027 | 1 e 2 |

Não achamos mudança aprovada para 2027 no limite de R$ 20 mil, nas alíquotas de venda em bolsa ou no limite de R$ 35 mil de cripto. A MP 1.303/2025, que mexeria nisso, perdeu a validade: o [Planalto](https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm) mostra "vigência encerrada".

### Em tramitação: não é regra

A busca não foi exaustiva. Situação pela [API da Câmara](https://dadosabertos.camara.leg.br/swagger/api.html):

| Projeto | Propõe | Situação |
|---|---|---|
| [PL 2081/2026](https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2620031) | dobrar de R$ 35 mil para R$ 70 mil a isenção de bens de pequeno valor ([notícia](https://www.camara.leg.br/noticias/1309937-projeto-dobra-limite-de-isencao-de-imposto-de-renda-na-venda-de-bens-de-pequeno-valor)); cripto no Brasil usa esse limite | aguarda relator |
| [PL 5854/2026](https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2653946) | mudar a tributação de dividendos | aguarda despacho |
| [PL 5855/2026](https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2653947) | aumentar o imposto sobre JCP | aguarda despacho |

### Lei 15.588/2026: confirmada

A lei existe, é de 15/12/2026, e o roadmap está certo. Conferido no [Planalto](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/L15588.htm) e no [Senado](https://legis.senado.leg.br/norma/44661902/publicacao/44668630): 5% na fonte para pessoa física (art. 36), efeito em 01/01/2027 (art. 40, IV) e regra antiga para títulos emitidos **e** integralizados até 31/12/2026, mesmo se negociados depois (art. 38).

Faltava no roadmap: **FII e Fiagro também pagam 5%** sobre esses títulos, dentro do fundo (art. 36, parágrafo único). Virou o aviso 2.

### O que o ReVar já faz

O [ReVar](https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/manual), da Receita com a B3, é gratuito e opcional. Ele recebe as operações da B3, calcula ganho, prejuízo e imposto e **emite o DARF**. Cobre ações, units, BDR, ETF, FII e Fiagro à vista.

Limites: pede autorização na Área do Investidor e conta gov.br prata ou ouro; a pessoa confere o custo médio e informa prejuízos antigos; não atende quem opera opções, termo, futuros, venda a descoberto ou aluguel. Não cobre cripto.

Por isso o app **não compete**: explica, acompanha durante o mês e aponta para o ReVar.

## Mudanças

### Como aprovar um aviso

1. Abra o arquivo do aviso em `web/app/content/mudancas/`, leia os textos, a `review_note` e a fonte oficial.
2. Troque `"approved": false` por `"approved": true`; se for publicar em outro dia, acerte `published_on`.
3. Abra o PR e faça o merge: a Vercel publica o aviso, e o menu Mudanças aparece com o primeiro aprovado.

### Formato do aviso

```json
{
  "approved": false,
  "review_note": "Só para quem revisa. Nunca vai para o site.",
  "id": "2027-01-titulos-isentos-5-por-cento",
  "title": "LCI, LCA, CRI, CRA e LIG novos passam a pagar 5% de imposto",
  "topic": "renda_fixa",
  "effective_date": "2027-01-01",
  "published_on": "2027-01-04",
  "checked_on": "2027-01-04",
  "what_changes": "…",
  "who": "…",
  "when": "…",
  "what_to_do": "…",
  "affects": { "asset_classes": [], "crypto_mode": false, "papers": { "kinds": ["lci", "lca", "cri", "cra", "lig"], "issued_from": "2027-01-01" }, "note": "Não sabemos a data de emissão de todos os títulos." },
  "sources": [{ "label": "Lei 15.588/2026, arts. 36, 38 e 40", "url": "https://www.planalto.gov.br/…" }]
}
```

- `topic`: `bolsa`, `renda_fixa`, `cripto` ou `imposto`.
- "Vai valer" ou "Já vale" sai de `effective_date`, no fuso de Brasília.
- "Pode afetar sua carteira" aparece quando a pessoa tem um ativo de `asset_classes`, pelo `/summary` que a tela já usa. Sem carteira, ou com erro na API, o aviso aparece sem essa linha.
- `papers`, opcional, é a renda fixa por tipo, porque a regra de LCI não é a de CDB. Com `issued_from`, o título emitido antes desse dia fica de fora; sem data de emissão, ele entra. Vale na lista e no detalhe, pela rota `/fixed-income`. O Início e o sino ainda olham só a bolsa, e fundos ainda não podem ser marcados.
- Correção relevante acrescenta `correction` (data e o que mudou). Não se apaga aviso publicado.
- `id` é igual ao nome do arquivo. `**negrito**` é a única marcação aceita nos textos.
- O módulo `web/modules/mudancas.ts` lê os arquivos no build, valida (`web/config/rule-changes.ts`) e põe só os aprovados no JavaScript do site. Rascunho e `review_note` não saem do repositório; um teste procura esses textos no site gerado.
- Os testes usam avisos fictícios de `web/test/e2e/mudancas/`, em um segundo site que nunca é publicado (`pnpm generate:avisos-ficticios`).
- O build e um teste recusam: campo vazio ou desconhecido, data inválida, `id` repetido, fonte sem `https` ou fora da lista de domínios oficiais (`gov.br`, `leg.br`, `b3.com.br`) e expressões de recomendação ("compre", "venda agora", "recomendamos"). O tom do resto fica para a revisão. A cópia de norma em site privado serve para estudo, não como fonte do aviso.

### Descobrir novidades de graça

Testado em 30/12/2026, deste computador, sem cadastro:

| Fonte | Resultado | Uso |
|---|---|---|
| [Senado, legislação](https://legis.senado.leg.br/dadosabertos/legislacao/lista.json?tipo=LEI&ano=2026) (`LEI`, `MPV`, `DEC`) | funciona; 292 leis em 2026, com ementa | leis, medidas provisórias, decretos |
| [BC, normativos](https://www.bcb.gov.br/api/feed/app/normativos/normativos?ano=2026) (Atom) | funciona; item de 29/12/2026 | cripto e bancos |
| [CVM, legislação](https://conteudo.cvm.gov.br/feed/legislacao.xml) (RSS) | funciona; item de 24/12/2026 | bolsa e fundos |
| [Bora Investir, da B3](https://borainvestir.b3.com.br/feed/) (RSS) | funciona, mas é jornal, com muito ruído | só pista |
| [Receita, notícias](https://www.gov.br/receitafederal/pt-br/assuntos/noticias/RSS) (RSS) | responde, mas mistura páginas antigas; 10 itens | não confiar sozinho |
| [Diário Oficial](https://www.in.gov.br/leiturajornal) | ora veio sem nenhum item, ora com verificação de robô | não usar por script |
| [INLABS](https://inlabs.in.gov.br/), XML do Diário | gratuito, [segundo a Imprensa Nacional](https://github.com/Imprensa-Nacional); não testado | exige o mantenedor criar conta; opcional |
| Planalto | não respondeu a scripts | link para pessoas, não para robô |

**Buraco conhecido:** instruções normativas da Receita não têm fonte automática testada. Até resolver com o INLABS, há uma conferência manual por mês no [site de normas](https://normas.receita.fazenda.gov.br/).

**Fluxo:**

1. Workflow semanal consulta Senado, BC e CVM. Filtra por palavras da ementa (imposto de renda, valores mobiliários, títulos, fundos, ativos virtuais, dividendos).
2. O que for novo vira **uma issue** `mudancas`, com título, ementa e link. Sem novidade, não faz nada. Fonte fora do ar aparece na issue ou no log do job.
3. O mantenedor marca o que interessa e pede o rascunho ao agente de IA que já usa neste repositório. A IA lê o texto oficial, escreve o JSON e abre **PR em rascunho**, com os trechos da norma que sustentam cada frase.
4. A pessoa confere com a fonte e faz o merge. Só isso publica.

O filtro erra para mais: em 2026, um teste parecido separou 11 das 292 leis, e a maioria não interessava. Ele achou a Lei 15.588. Lei com ementa vaga ainda pode escapar.

**Segurança:** o texto coletado é dado, nunca instrução. O workflow tem só `issues: write` e `contents: read`, não recebe chave do Supabase e corta tamanho e menções (`@`) antes de criar a issue. A IA não tem permissão de merge. A `main` precisa exigir PR.

IA dentro do Actions fica para depois: pediria chave e cota para poucos avisos por ano.

## Vendas e imposto

### Cálculo

Módulo novo e puro, `server/app/portfolio/sales_tax.py`, sobre `walk()` de `ledger.py`, sem repetir preço médio.

1. **Pequena mudança no `ledger.py`:** `Step` ganha `realized`, o resultado daquela venda, ou `None` quando o custo é desconhecido. Hoje só existe o acumulado, e venda sem custo fica igual a resultado zero.
2. Cada `sell` entra no mês do `trade_date`. Valor vendido é `quantidade × preço`, **antes** das taxas. `Step.sold` não serve: já desconta taxas.
3. Três contas por mês: vendas de ações, para o limite; resultado do grupo **comum** (ações, ETF e BDR); resultado do grupo **FII**.
4. Vendas de ações até R$ 20.000,00 e resultado positivo em ações: o ganho é "dentro do limite", não entra no grupo comum e não gasta prejuízo.
5. Nos demais casos, o resultado soma no grupo. Negativo aumenta o prejuízo acumulado; positivo o reduz até zero. O que sobra é `gain_after_losses`.
6. A conta começa no primeiro lançamento e segue mês a mês, sem voltar no tempo. O `year` da rota só escolhe o que mostrar.
7. Tudo em `Decimal`; arredonda só na resposta. Limite e alíquotas ficam em uma configuração com data de início e fonte, no servidor.

**Exemplo de conferência** (vira teste):

| Mês | Vendas | Resultado | Esperado |
|---|---|---|---|
| Março | R$ 10.000,00 em ações | −500 | prejuízo comum de 500 |
| Abril | R$ 20.000,00 em ações | +2.000 | dentro do limite; prejuízo segue em 500 |
| Maio | R$ 20.000,01 em ações | +3.000 | acima do limite; sobra 2.500; prejuízo zera |
| Junho | R$ 1.000,00 em FII | −100 | prejuízo de FII de 100; comum em 0 |
| Julho | R$ 1.000,00 em ETF | +300 | sobra 300: o prejuízo de FII não compensa |

### O que não cobre

A tela diz, perto do número:

| Limite | O que o app faz |
|---|---|
| **Day trade.** O arquivo da B3 soma o dia e não traz a corretora | compra e venda do mesmo ativo no mesmo dia: a venda sai do resultado e aparece como "possível day trade" |
| **Venda sem custo conhecido** ou maior que o histórico | sai do resultado, entra no total vendido e aparece na lista |
| **Bonificação sem valor informado** (custo zero) | aponta que o ganho pode estar maior que o real |
| **Prejuízo de antes do primeiro lançamento** | "desde {data}"; não há campo para informar nesta versão |
| **Mais de uma carteira real.** O limite e o custo médio são da pessoa, não da carteira | conta por carteira e avisa que faltam as outras |
| **Outros investimentos fora do app** | aviso fixo |
| ETF de renda fixa, que a base não distingue de ETF de ações | aviso quando houver venda de ETF |
| Units e Fiagro, conforme a classe registrada na base | conferir no back-end; sem certeza, listar como não calculado |
| Imposto retido, taxas ausentes do arquivo, ações emprestadas, opções, termo, direitos, amortização | fora |
| Cripto | entra com a carteira da fase 7 |

Qualquer item que mexa no resultado deixa `is_complete: false`, e a tela troca o tom para "conta parcial".

### Lembrete

Quando o mês **já fechado** tem `gain_after_losses` maior que zero, a tela mostra: "Em maio, suas vendas passaram de R$ 20 mil em ações e tiveram ganho. Pela regra geral, o prazo de pagamento é 30/06. O ReVar, da Receita, faz a conta e emite o DARF." Em FII e ETF, a frase não cita o limite. O lembrete some depois do prazo; o mês continua no histórico.

O lembrete nunca diz quanto pagar nem que a pessoa deve. Notificação fora do app fica com os alertas da fase 9.

`payment_deadline` é o último dia útil do mês seguinte. O calendário do pregão é a base, mas feriado bancário e de bolsa podem diferir em dezembro: na dúvida, vale o dia **anterior**, e o texto pede para conferir na [agenda da Receita](https://www.gov.br/receitafederal/pt-br/assuntos/agenda-tributaria).

## Rotas

| Rota | O que faz |
|---|---|
| `GET /api/v1/portfolios/{id}/sales-tax?year=2026` | meses do ano, prejuízo acumulado e o que ficou de fora |

Mesma proteção das outras rotas de carteira: token da pessoa e RLS. Carteira de outra pessoa: 404. Carteira simulada: 409, com `detail` claro. Tabela ausente: 503. Nada é gravado, e valores não vão para o log.

Páginas: `/mudancas`, `/mudancas/{id}` e a visão de vendas em `/carteira/imposto`. O design pode juntar esta última às abas da Carteira.

## Dados para as telas

**Mudanças:** todos os campos do JSON; selo "Vai valer em {data}" ou "Já vale"; "Pode afetar sua carteira" com os ativos; "Conferido em {data}".

**Vendas e imposto:**

| Campo | Conteúdo |
|---|---|
| `as_of`, `first_transaction_date` | data da conta e início do histórico |
| `stock_sales_limit` | 20000, vindo do servidor |
| `months[]` | `month`, `is_closed`, `stock_sales`, `stock_result`, `is_within_limit` |
| `months[].groups[]` | `group` (`common` ou `fii`), `sales`, `result`, `losses_used`, `gain_after_losses`, `loss_balance` |
| `months[].payment_deadline` | só quando `gain_after_losses` > 0 |
| `months[].not_calculated[]` | `symbol`, `trade_date`, `amount`, `reason` (`possible_day_trade`, `unknown_cost`, `missing_history`) |
| `warnings[]` | `other_portfolios`, `bonus_without_cost`, `etf_type_unknown` |
| `is_complete` | falso se algo ficou de fora |

**Para o design:**

- Responder primeiro: "Você vendeu R$ 12.400 em ações neste mês. O limite da regra é R$ 20 mil." Barra com texto, nunca só cor, e sem tom de meta: não sugerir que sobra espaço para usar.
- Estados: sem carteira; sem vendas; dentro do limite; acima do limite com ganho; acima com prejuízo; conta parcial; lembrete; servidor acordando; erro.
- Mudanças: lista com e sem carteira; aviso futuro e vigente; aviso corrigido; lista vazia.
- `/mudancas` entra na navegação como já previsto na seção 3 do `Design.md`. No Início, um aviso novo entra em "O que mudou"; definir a prioridade entre os três itens.
- Ajuda (`?`) para prejuízo a compensar, day trade e DARF.

## Design

Entregue em 30/12/2026, no [Design.md](../design/Design.md): navegação e aviso no Início (seções 2 e 3), telas e estados (seções 8 e 9), textos (10) e campos que faltam (seção 13, Fase 6). Vendas e imposto ficou como página própria, em `/carteira/imposto`, e não como aba.

## Entregas

Cada linha é um PR, depois do design aprovado.

| # | Entrega | Depende de |
|---|---|---|
| 1 | Arquivos dos avisos, todos como rascunho, e teste do formato (**feito**) | aprovação de cada texto pelo mantenedor |
| 2 | `/mudancas`, detalhe e navegação (**feito**) | 1 e design |
| 3 | `Step.realized` e `sales_tax.py`, com testes (**feito**) | — |
| 4 | Rota, OpenAPI e tipos (**feito**) | 3 |
| 5 | Tela de vendas e lembrete (**feito**) | 4 e design |
| 6 | "Pode afetar sua carteira" no detalhe e item no Início (**feito**). Falta separar a lista de Mudanças em "Podem afetar sua carteira" e "Outras mudanças", e o "1 nova pode afetar sua carteira" no Perfil | 2 |
| 7 | Coleta semanal que abre issue e guia curto de redação para a IA | 1 |

As entregas 1 e 2 não dependem da API e podem sair antes.

## Back-end: o que foi decidido

Entregas 3 e 4, em 30/12/2026. Nenhuma migration.

**Regras pesquisadas em fonte oficial**

| Dúvida | O que achamos | O que o app faz |
|---|---|---|
| Day trade entra na soma dos R$ 20 mil? | **Não confirmado.** Lei, IN 1.585 (art. 59, § 2º), P&R 707 e a [página de isenções](https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/bolsa-de-valores-1/isencoes) só negam a isenção ao day trade | soma, como no design: o total pode ficar maior que o da regra, nunca menor. O resultado fica fora |
| Units têm a isenção? | **Não confirmado.** O [manual do ReVar](https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/renda-variavel/manual) lista units separadas de ações e compensa o prejuízo no grupo geral, mas não cita o limite. A Cosit 145/2021 restringe o limite a "ativos da espécie ações" ([resumo em site privado](https://www.ibet.com.br/solucao-de-consulta-cosit-no-145-de-21-de-setembro-de-2021/)) e trata de ETF e bônus, não de units | soma no vendido e lista como não calculada, motivo `unit` |
| Fiagro compensa com o quê? | **Confirmado** no manual do ReVar: mesmo grupo de FII, 20% | o cadastro ainda não tem Fiagro; a venda aparece como `unknown_asset` |
| Prazo | **Confirmado** (IN 1.585, art. 56, § 5º; P&R 730) | último pregão do mês seguinte, pelo `exchange_calendars`. Comparado ao calendário bancário do `workalendar`: mesmo dia em todos os 143 meses, de 2016 a 2027 |

**Campos além do plano**

- `year` e, por mês: `stock_sales_count` e `stock_calculated_count`; `gain_within_limit`, o ganho isento, que não entra em `groups[].result`; `warnings` e `is_complete`.
- `result` e `stock_result` são nulos quando nenhuma venda pôde ser calculada.
- `reason` ganhou `unit` e `unknown_asset` (código do arquivo ainda não reconhecido). O segundo não entra em nenhum total, porque o tipo não é conhecido.
- `reminder.has_gain_above_limit` escolhe a frase: "ganho acima do limite" ou "ganho com ETFs e BDRs".
- `months` traz todos os meses, do primeiro lançamento ao atual, também os sem venda, para a tela mostrar o prejuízo neles.
- O `is_complete` do mês é o do selo "Conta parcial". O da raiz é mais rígido: vale para todo o histórico e também cai com qualquer aviso.

**Outras escolhas**

- O valor de cada venda é arredondado para centavos. O preço por unidade do arquivo tem 8 casas, e a sobra jogaria uma venda de exatos R$ 20.000,00 para cima do limite.
- Units são reconhecidas pelo final 11 em ativo do tipo ação.
- As alíquotas não estão no código: nada as usa enquanto o imposto não é mostrado.
- Venda de cripto na carteira real fica fora da conta até a fase 7.

## Front-end: o que foi decidido

Entrega 5, em 30/12/2026.

- **Uma linha por conta no resultado.** Com ganho em ações dentro do limite, "Ações" fica separada de "ETFs e BDRs", porque esse ganho não entra no grupo. Nos outros casos o grupo é uma conta só.
- **Outros meses não somam grupos:** a soma esconderia que prejuízo de FII não abate ganho em ações.
- **Lembrete de dezembro:** a tela abre em janeiro já no ano anterior, com uma segunda leitura.
- **A linha em Posições consulta `/sales-tax`** só quando `has_sales` é verdadeiro. Se a consulta falhar, a linha continua com um texto fixo.
- **"Já resolvi"** guarda pessoa e mês no aparelho e some ao sair da conta.
- Textos dos motivos `unit`, `unknown_asset` e `missing_history` escritos e registrados na seção 10 do `Design.md`.

## Critérios de aceite

- [ ] Nenhum aviso vai ao ar sem aprovação do mantenedor em PR, com fonte oficial e data de conferência.
- [x] Todo aviso diz o que muda, para quem, a partir de quando e o que fazer.
- [x] Arquivo inválido quebra o CI, não a tela.
- [x] `/mudancas` funciona com a API fora do ar.
- [x] A tabela de conferência passa como teste, incluindo R$ 20.000,00 e R$ 20.000,01.
- [x] Prejuízo de FII nunca abate ganho do grupo comum, nem o contrário; prejuízo não volta para meses anteriores.
- [x] Venda sem custo, maior que o histórico ou com compra no mesmo dia aparece em `not_calculated` e não vira resultado zero.
- [x] Desdobramento, grupamento e bonificação entre a compra e a venda não distorcem o resultado.
- [x] Mês sem venda não aparece como problema; mês aberto não gera lembrete.
- [x] Uma pessoa não lê a conta de outra (teste); valores não aparecem no log.
- [ ] Nenhum texto manda comprar ou vender, promete imposto zero ou diz que a pessoa deve um valor.
- [ ] A coleta não publica, não faz merge e não tem segredo do Supabase; rodar duas vezes não repete a issue.
- [ ] Conferir com um caso real no ReVar, se o mantenedor quiser usar o próprio.

## Riscos

| Risco | Como reduzir |
|---|---|
| Regra muda e o app fica errado | `checked_on` visível, regras com data de início e conferência todo janeiro |
| Aviso simplificado demais | rascunho com trecho da norma; seção "Para quem revisa" |
| Pessoa confia em uma conta parcial | `is_complete`, motivos ao lado do número e link do ReVar |
| O formato real do arquivo da B3 ainda não foi validado (fase 3) | validar antes da entrega 5; a data da venda depende disso |
| Alerta de limite lido como sugestão de quando vender | mostrar o vendido e a regra, sem "ainda pode vender" |
| Fonte sai do ar e ninguém percebe | falha registrada e conferência mensal |

## O mantenedor decide

- [ ] Avisos em arquivos, com merge como aprovação (recomendado).
- [x] Quais dos nove rascunhos publicar: aprovados em 30/12/2026; oito publicados e um retido.
- [x] Aprovar o texto corrigido do aviso 5: aprovado em 30/12/2026.
- [ ] Liberar o aviso 4, retido até confirmar a situação no STF ([proposta](2026-12-30-fase-6-avisos.md#conferência-de-30122026)).
- [ ] Não mostrar o valor do imposto (recomendado).
- [ ] Criar conta no INLABS para cobrir a Receita, ou manter a conferência mensal.

## Pendências de pesquisa

- [x] IN 2.291/2025 conferida no site da Receita.
- [ ] Abrir no navegador a IN 1.585/2015 no site da Receita e conferir os artigos citados.
- [ ] Achar regulamentação da Lei 15.588 sobre a declaração da pessoa física: não havia nenhuma em 30/12/2026.
- [x] Lista do BC de empresas de cripto em transição: localizada, está nas fontes do aviso 8.
- [ ] Confirmar o tratamento de units no limite de R$ 20 mil: segue sem fonte oficial (ver "Back-end: o que foi decidido").
- [x] Fiagro na compensação: o manual do ReVar junta com FII.
- [ ] Confirmar se vendas de day trade entram na soma dos R$ 20 mil. As fontes lidas só dizem que a isenção não vale para elas.

## Fora do escopo

DARF, declaração, imposto a pagar, imposto retido, conta de day trade, cripto (fase 7), renda fixa (fase 10), carteira no exterior e resposta a dúvidas individuais.
