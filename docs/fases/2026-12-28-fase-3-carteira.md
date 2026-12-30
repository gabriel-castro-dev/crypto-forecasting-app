# Fase 3 — Carteira

ADRs: 0005, 0007 · Etapas: plano, **design**, back-end, front-end, fechamento · Depende das Fases 1 e 2

## Objetivo

A pessoa sobe o Excel da Área do Investidor da B3 e vê o que tem, quanto rendeu contra CDI e Ibovespa, o que vai receber e onde está o risco.

> **Falta validar com um arquivo real.** O back-end foi feito sem exemplos: o formato veio de projetos públicos que leem esses relatórios. Antes de abrir a importação para outras pessoas, importar um arquivo de Movimentação e um de Posição de verdade e conferir quantidades, preços e JCP. Se algum nome for diferente, a mudança é só em `server/app/portfolio/b3_format.py`.

## Antes do back-end

- [ ] Mantenedor: fornecer exemplos dos relatórios de **posição** e de **movimentação**, sem CPF, nome nem número de conta. Não achamos descrição oficial das colunas.
- [x] Decidir qual relatório é obrigatório: nenhum dos dois. Com a Movimentação há rentabilidade passada; só com a Posição, a contagem começa no dia do arquivo. Texto original: Movimentação permite calcular rentabilidade passada; posição mostra só a foto do dia.

## Banco

| Tabela | Conteúdo |
|---|---|
| `portfolios` | dono, nome, tipo (`real` ou `simulated`) |
| `portfolio_transactions` | ativo, tipo, quantidade, preço, custos, data, origem, impressão digital da linha |
| `portfolio_snapshots` | posição informada pelo arquivo, para conferência |
| `import_batches` | data, tipo de relatório, linhas aceitas e recusadas, períodos cobertos |

- **Primeiras tabelas em que a pessoa escreve.** RLS por `auth.uid()` em leitura, criação, alteração e exclusão, com teste provando que uma pessoa não vê nem altera dados de outra.
- Valores em `numeric`, nunca ponto flutuante.

## Importação

- Arquivo lido em memória e **descartado**. Nada de CPF ou número de conta no banco ou no log.
- Limites de tamanho, de linhas e de tamanho descompactado; só `.xlsx`; fórmulas são ignoradas.
- Prévia antes de gravar: o que entra, o que já existe e o que não foi reconhecido.
- Subir o mesmo arquivo de novo não duplica nada.
- Duas compras iguais no mesmo dia são legítimas: a impressão digital precisa contar repetições.
- Cadastro manual para quem não quer usar arquivo e para corrigir diferenças.

## Cálculos

- **Preço médio** com custos, desdobramento, grupamento e bonificação.
- **Rentabilidade** ponderada pelo tempo, para que aportes não distorçam a comparação com CDI e Ibovespa.
- Só com relatório de posição, a comparação começa na data da importação, e a tela diz isso.
- **Proventos:** recebidos e a receber, conforme a quantidade na data-com. Separar "anunciado" de "pago".
- **Raio-X:** peso por ativo, setor e tipo; maior posição; oscilação da carteira; maior queda; sensibilidade ao Ibovespa. Cada número com uma frase simples.

## API

`GET/POST /portfolios`, `POST /portfolios/{id}/imports/preview`, `POST /portfolios/{id}/imports`, `GET /portfolios/{id}/summary`, `/performance`, `/income`, `/risk`, mais criar, editar e excluir transações.

Conta: `GET /account/export` e `DELETE /account`, que apaga Supabase **e** Firestore. Se uma parte falhar, a operação pode ser repetida até concluir.

## Back-end entregue (30/12/2026)

- [x] Modelo de ameaças antes do código: `docs/seguranca/2026-12-30-carteira.md`.
- [x] Tabelas, RLS, limites por pessoa e funções: `supabase/migrations/20261230130000_portfolios.sql`.
- [x] Leitura dos relatórios, prévia, importação, desfazer, códigos não reconhecidos e diferenças.
- [x] Lançamento manual, com edição e exclusão.
- [x] `/summary`, `/performance`, `/income`, `/risk`.
- [x] `/account`, `/account/export` e `DELETE /account`.
- [x] Preço diário para ativo de carteira fora do universo.
- [ ] Validar com arquivos reais da B3.
- [ ] Ligar os proventos anunciados quando a fase 1 entrar: em `get_portfolio_service` (`server/app/controllers/deps.py`), passar `payouts=PayoutsService(CorporateEventsRepository(supabase=supabase))`. Cálculo e testes já usam esse formato. Até lá, `/income` traz só o que veio no arquivo e responde `has_announcements: false`.
- [x] `/portfolios/{id}/signals`: `is_new` compara com o pregão anterior que teve previsão, por ativo, tipo e prazo.

### Formato dos arquivos

A B3 não publica o formato. Fontes, todas de código aberto:

| Fonte | O que ela mostra |
|---|---|
| [carteira-b3](https://github.com/henriquecorrea27/carteira-b3/blob/main/backend/tests/fixtures/b3/README.md) | Movimentação, conferida pelo autor com extratos reais em 08/10/2026: datas em texto, `-` no vazio, área usada declarada como `A1`, JCP líquido |
| [ia-invest](https://github.com/bducraux/ia-invest/blob/main/extractors/b3_movimentacao_xlsx.py) | nomes dos eventos e das frações |
| [tickerlab](https://github.com/tbc174/tickerlab/blob/main/scripts/gerar_planilhas_de_exemplo.py) | exemplo completo de Movimentação, com JCP líquido |
| [treasury](https://github.com/knuppe/treasury/tree/main/crates/treasury-core/src/import/b3) | Posição, com uma aba por tipo de ativo e linha de total |
| [b3-portfolio-manager](https://github.com/lralles/b3-portfolio-manager/tree/main/src/ingestion) | colunas da Posição e tradução dos movimentos |
| [COIR](https://github.com/MarceloPCF/COIR/blob/main/coir/servicos/conciliacao.py) | custódia muda na liquidação: D+2 desde 27/05/2019, antes D+3 |

A conferir com o arquivo real: nomes das colunas e das abas; JCP líquido; `Grupamento` trazer o total depois do evento, e `Desdobro`, as unidades creditadas; ação emprestada entrar ou não na quantidade da Posição.

### Decisões

| Decisão | Motivo |
|---|---|
| Data do negócio, não a do arquivo | o arquivo traz a liquidação, dois pregões depois. A data-com e a rentabilidade contam pelo negócio |
| Lançamento à mão ou de ordem casa com a linha do arquivo do dia do negócio até a liquidação, por ativo, operação e quantidade. Vários do mesmo dia casam pela soma | o arquivo soma os negócios do dia em uma linha |
| "Já tenho" **substitui** o que veio antes | quem informou a posição e depois importou a história teria tudo em dobro |
| A Posição só abre ativo sem história; nos demais, serve para conferir | cobrir a diferença esconderia o erro |
| Evento que o app não calcula (incorporação, cisão, estorno) é listado, não adivinhado | aparece em `rejected`, e a Posição mostra a diferença |
| Imposto do arquivo: `tax_status` ganhou o valor `reported` | é o que a B3 creditou, não uma estimativa |
| Provento entra na rentabilidade no dia seguinte à data-com, quando se sabe qual é; senão, no pagamento | é quando o preço cai |
| Resultado em reais inclui `realized_result` | sem ele, a soma não fecha para quem já vendeu |
| Oscilação e sensibilidade usam os pesos de hoje nos últimos 12 meses; a maior queda é a da carteira real | carteira nova também precisa de resposta, e a queda tem de bater com o gráfico |
| "Dia comum" é a mediana da variação diária | um dia como 26/10/2026 não distorce |

### Limites conhecidos

- **Lançamento sem repetição.** `POST /transactions` aceita `idempotency_key` (UUID, opcional, única por carteira). Repetir com os mesmos dados devolve o lançamento já gravado; com outros, 409. Corrigir e enviar de novo pede uma chave nova.
- **Desdobramento, grupamento e bonificação** vêm do arquivo ou do lançamento manual; o app avisa e nunca muda a quantidade sozinho. `open_issues.missing_splits`, em `/summary`, mostra o evento da B3 sem lançamento, um por ativo, com os valores para lançar. Some quando há lançamento do mesmo sentido a partir de 5 dias antes do evento, ou posição informada ou ajuste depois dele. Quem digitou compras antigas já na quantidade de hoje recebe um aviso que não procede, e ainda não há como dispensá-lo.
- **Negócio com outra data:** na importação, `possible_duplicate_of` aponta a ordem marcada como executada depois do pregão da linha, com a mesma quantidade. É só aviso: data diferente não prova que é o mesmo negócio.
- Bonificação entra com custo zero quando o arquivo não informa o valor; dá para editar.
- Ativo novo na base fica sem preço até o `b3-daily` da manhã seguinte.
- Subscrição, aluguel, opções, futuros, renda fixa e Tesouro ficam fora da carteira.
- Duas linhas idênticas de corretoras diferentes, em arquivos separados por corretora, contam como uma.

### Para as próximas fases

- **Fase 5:** `app/portfolio/ledger.py` (`walk`, `positions_at`) calcula posição sem banco. `PortfolioRepository.add_transaction` grava com `source="order"`, e a importação já reconhece esse lançamento. A carteira simulada usa `kind="simulated"`. Um job que grave nela precisa de grants próprios para `service_role`.

## Front-end

Início com resumo real, tela Carteira, importação em três passos com ajuda para baixar o arquivo e calendário de proventos.

Entregue em 30/12/2026:

- [x] Início com e sem carteira, aberto na hora com a cópia do aparelho.
- [x] Carteira: Posições, Desempenho, Proventos e Raio-X. "Adicionar" com as duas opções.
- [x] Importar, conferir diferença ou código não reconhecido, lançar, corrigir e excluir.
- [x] Perfil: exportar e apagar conta.
- [x] Conferir no site da B3 o caminho dos menus descrito na ajuda; ele veio de um guia de 2022.

| Decisão | Motivo |
|---|---|
| "Desde 10/06" sempre que a carteira começou no meio do ano, não só nos primeiros 30 dias | "Em 2026" diria um período que o número não cobre |
| "O que mudou" mostra só provento **pago**; o anunciado fica em "Você vai receber" | a API não informa a data do anúncio, então não dá para saber se é novo |
| Arquivo recusado sai da lista e os outros seguem | a API recusa tudo por um arquivo ruim, e a pessoa teria de recomeçar |
| `/carteira/conferir` resolve também os códigos deixados para depois | o design pede "Resolver", sem tela própria |
| Lançamentos de um ativo aparecem embaixo do formulário, para corrigir ou excluir | o design diz que a mesma tela edita, sem dizer por onde se chega |
| Gráficos em SVG, com as medidas em função pura (`utils/line-chart.ts`) | o nome na ponta da linha, o teclado e a rolagem com o dedo do design pediriam contornar o Lightweight Charts |
| Com a carteira indisponível (503), o Início mostra os mais negociados e o caminho para Descobrir | a tela precisa servir antes de as tabelas existirem |

Para a **fase 5**: o Início já lê `GET /orders`, mas só pergunta quando a rota `/ordens/{id}` existir no site; aí liga sozinho. "Já executei" abre `/ordens/{id}?executei=1`, que deve mostrar o formulário de execução. "Não executei", na ordem vencida, grava direto do Início. Depois de executar, chamar `usePortfolioChanged()`, que também atualiza essa pergunta.

Limites: código que nunca terá ativo (uma empresa que saiu da bolsa, por exemplo) continua como próximo passo, porque ainda não há como descartá-lo; e a tela não foi usada com a API real nem com um arquivo real da B3.

## Critérios de aceite

- [ ] Posição calculada bate com a B3 nos arquivos de exemplo; toda diferença é mostrada, não escondida.
- [x] Rentabilidade conferida à mão em um caso com aporte, venda e provento (`test_deposit_sale_and_payout_by_hand`).
- [x] Arquivo malformado, gigante ou de outro formato é recusado com mensagem clara.
- [x] Excluir a conta não deixa linha da pessoa em lugar nenhum.
- [x] `threat-modeling` feito antes do código da importação.

## Fora do escopo

Imposto (Fase 6), cripto por chave (Fase 7) e renda fixa.
