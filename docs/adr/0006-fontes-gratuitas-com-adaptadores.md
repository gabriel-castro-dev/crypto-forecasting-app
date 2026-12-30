# ADR-0006 — Dados da B3 por fontes gratuitas, atrás de adaptadores trocáveis

Data: 2026-12-28 · Status: aceito

## Contexto

O projeto não gera receita, então custo recorrente precisa ficar perto de zero. Não existe uma fonte gratuita única que cubra preço, proventos, setor, balanços e CDI. As que existem podem mudar, bloquear ou limitar o acesso sem aviso.

## Decisão

| Necessidade | Fonte principal | Reserva |
|---|---|---|
| Preços diários e Ibovespa | Yahoo Finance: histórico baixado uma vez e guardado, depois atualização diária | bolsai grátis (200 consultas/dia) |
| Proventos anunciados | CVM (documentos de proventos) para ações, FNET para FIIs | JSON público da B3, para confirmar e para BDR |
| Setor e composição do Ibovespa | JSON público da B3, em cache | cadastro manual versionado |
| Balanços | CVM (DFP, ITR, informe mensal de FII) | — |
| CDI | Banco Central, SGS série 12 | — |
| Ranking de negociação | lista pública da brapi | — |
| Calendário de pregão | biblioteca `exchange_calendars` (`BVMF`) | — |

- Cada necessidade é uma **porta** (interface) própria. O resto do sistema nunca importa o cliente de uma fonte.
- Toda linha guarda `source`. Trocar de fonte não pode misturar séries com ajustes diferentes no mesmo ativo.
- A API do produto nunca consulta a fonte externa durante uma requisição do usuário; lê só o que os jobs gravaram. Exceção desde 30/12/2026: o preço atual ([ADR-0015](0015-preco-atual-sem-gravar.md)).
- Nenhum dado de mercado entra no repositório git.

**Atualização de 30/12/2026:** o JSON da B3 virou a referência dos proventos, e não só a confirmação: é a única fonte com o tipo e já traz as retificações. CVM e FNET continuam necessários porque avisam antes. Como as três se juntam está no plano da fase 1.

## Alternativas descartadas

- brapi Pro (R$ 139,99/mês): resolve quase tudo, mas o custo não se justifica agora. O plano grátis (1.000 consultas/mês, 3 meses de histórico) não cobre o histórico.
- API da Área do Investidor da B3: piso de R$ 500/mês a partir de janeiro de 2027.
- Baixar o COTAHIST por robô: a página da B3 proíbe coleta automatizada.

## Consequências

- Os termos do Yahoo proíbem acesso automatizado sem permissão. O risco prático é bloqueio, por isso a reserva precisa funcionar de verdade, com teste.
- Em 28/12/2026, Yahoo, CVM e FNET responderam a partir do GitHub Actions em uma execução de teste (150 ativos). O comportamento com uso diário ainda precisa ser observado.
- Lacunas conhecidas: aviso de provento muito próximo da data-com pode escapar (índice da CVM é semanal), BDR não tem fonte de provento futuro, e o Yahoo tem buracos em proventos de FII entre 2018 e 2021, o que torna suspeito o preço ajustado desse período.
