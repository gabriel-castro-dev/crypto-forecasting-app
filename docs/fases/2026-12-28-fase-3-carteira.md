# Fase 3 — Carteira

ADRs: 0005, 0007 · Etapas: plano, **design**, back-end, front-end, fechamento · Depende das Fases 1 e 2

## Objetivo

A pessoa sobe o Excel da Área do Investidor da B3 e vê o que tem, quanto rendeu contra CDI e Ibovespa, o que vai receber e onde está o risco.

## Antes do back-end

- [ ] Mantenedor: fornecer exemplos dos relatórios de **posição** e de **movimentação**, sem CPF, nome nem número de conta. Não achamos descrição oficial das colunas.
- [ ] Decidir com os arquivos na mão qual relatório é obrigatório. Movimentação permite calcular rentabilidade passada; posição mostra só a foto do dia.

## Banco

| Tabela | Conteúdo |
|---|---|
| `portfolios` | dono, nome, tipo (`real` ou `simulated`) |
| `portfolio_transactions` | ativo, tipo, quantidade, preço, custos, data, origem, impressão digital da linha |
| `portfolio_snapshots` | posição informada pelo arquivo, para conferência |
| `import_batches` | data, tipo de relatório, linhas aceitas e recusadas |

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

## Front-end

Início com resumo real, tela Carteira, importação em três passos com ajuda para baixar o arquivo e calendário de proventos.

## Critérios de aceite

- Posição calculada bate com a B3 nos arquivos de exemplo; toda diferença é mostrada, não escondida.
- Rentabilidade conferida à mão em um caso com aporte, venda e provento.
- Arquivo malformado, gigante ou de outro formato é recusado com mensagem clara.
- Excluir a conta não deixa linha da pessoa em lugar nenhum.
- `threat-modeling` feito antes do código da importação.

## Fora do escopo

Imposto (Fase 6), cripto por chave (Fase 7) e renda fixa.
