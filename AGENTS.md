# AGENTS.md

**Investclaro** é um copiloto de carteira para quem investe no longo prazo na B3: bolsa (ação, ETF, FII, BDR), renda fixa e fundos. Cripto é o segundo modo. Público, de código aberto e não comercial. O repositório ainda se chama `crypto-forecasting-app`.

## Leia conforme a tarefa

| Tarefa | Documento |
|---|---|
| achar o arquivo, o teste e o documento de um assunto | `ONDE-MEXER.md` |
| rota, coleta, migration, teste ou variável do back-end | `server/README.md` |
| tela, componente, tipos da API ou teste do site | `web/README.md` |
| commit, branch, PR e verificações | `CONTRIBUTING.md` |
| o que fazer e em que ordem | `docs/ROADMAP.md` |
| executar uma fase | `docs/fases/README.md` |
| nome de um conceito | `CONTEXT.md` |

## Regras que valem sempre

- **O app informa e a pessoa decide:** nunca escrever "compre" ou "venda" como recomendação, nem enviar ordem sem confirmação.
- **Ordem de trabalho:** plano, design, back-end, front-end. Não implemente antes de o plano e o design estarem aprovados.
- **Custo:** só fontes e serviços gratuitos.
- **Dado pessoal:** nenhum extrato, valor ou código de carteira real em código, teste, documento, commit ou busca. Fixtures são inventadas (`server/tests/portfolio/b3_files.py`, `inter_files.py`).
- **Commits:** pequenos, em português, `tipo(área): o que muda`, sem coautoria nem menção a IA.
- **Migration aplicada nunca é editada.** Crie outra. O mantenedor as aplica à mão depois do merge, então o código precisa funcionar sem elas (503 só na rota afetada, coleta que avisa e segue).
- **Reservado ao mantenedor:** detecção de preço parado com volume zero em `server/app/market_data/quality.py` e IPCA como índice.

## Onde roda

| Componente | Tecnologia | Hospedagem |
|---|---|---|
| Site (`web/`) | Vue 3, Nuxt 4 (SPA estática), Nuxt UI v4, Tailwind v4, Lightweight Charts v5 | Vercel |
| API (`server/app/main.py`) | FastAPI, Python 3.13, `uv` | Render, plano grátis: dorme após 15 minutos (ADR-0012) |
| Coletas e modelos | `server/jobs.py`, `app/ml/`, em imagens Docker do GHCR | GitHub Actions |
| Banco e login | PostgreSQL com RLS, Supabase Auth | Supabase |
| Preferências e leitura do dia | Firestore, pelo Admin SDK | Firebase |

Merge na `main` publica site, API e imagens. `server/main.py` só testa a conexão com a Binance: **não é a API**.

## Back-end

Caminho de um pedido: `controllers/` → `services/` → `portfolio/` ou `orders/` (contas puras, sem banco) e `repositories/` (único acesso ao banco). `controllers/deps.py` monta tudo. O que o nome dos arquivos não conta:

- **A API nunca recebe a `SUPABASE_KEY`** (service_role). Ela usa a chave pública com o token da pessoa, e o RLS decide.
- **`/summary` é só bolsa; `/wealth` é tudo.** Renda fixa e fundos têm tabelas próprias e entram no total pelo contrato `portfolio/off_exchange.py`, ligado em um ponto só: `get_off_exchange_books`.
- **Renda fixa (ADR-0014):** todo valor diz de onde veio (`reported`, `estimated`, `cost`). A taxa de um papel nunca serve para outro. IPCA+ não é estimado.
- **Fundos:** PDF só do Banco Inter, aberto em processo separado; cotas da CVM pelo job `funds`.
- **Preço (ADR-0015):** `B3_PRICES_OF_THE_DAY` fica **desligado** no site público, que mostra o fechamento do pregão anterior: o preço do dia pede contrato com a B3. A cotação atual nunca é gravada.
- **Mercado:** `/market/session` (resumo do pregão), `/market/indexes` e `/market/payouts`.
- **Avisos do sino:** `/notifications`, calculados na hora. Só a leitura é gravada.
- **Notícias (ADR-0013):** só título, fonte, data e link. O assunto sai de regras de palavras, em `news/config/topics.yml`. `NEWS_AI_RESCUE`, o resgate de manchetes por IA, está **desligado**.
- **Previsão da B3:** `app/ml/b3/`. Nenhum modelo passou no gate, então o app publica a faixa histórica. Cripto usa `app/ml/` (ADR-0004).
- **Imports sem efeito colateral;** testes rodam sem rede e sem `.env`.

### Coletas (UTC)

| Workflow | Job | Cron |
|---|---|---|
| `b3_jobs.yml` | `b3-daily`, depois `b3-evaluate` e `b3-forecast` | `7 10` e `30 13 * * 2-6` |
| | `b3-events`; de manhã, também as previsões | `30 11 * * 2-6` e `40 21 * * 1-5` |
| | `funds` | `15 12 * * 2-6` |
| | `b3-universe` | `7 12 1 1,4,7,10 *` |
| `news_jobs.yml` | `news` | `23 5`, `23 20` e `23 23 * * *` |
| `crypto_jobs.yml` | `hourly` (resumo de 24 h e livro de ofertas) | `17 * * * *` |
| | `daily`, features, retenção e `ml-forecast`, em sequência | `11 0 * * *` |
| | `ml-evaluate` | `41 2 * * 1` |

O GitHub atrasa horas. Mudou um cron? Mude também os `if` que comparam `github.event.schedule` no mesmo arquivo. Só rode coleta contra um Supabase de teste.

### Banco

RLS em todas as tabelas; tabela nova nasce sem acesso até receber uma policy. Dado de mercado: leitura para `authenticated`, escrita só para `service_role`. Dado de pessoa: policy de dono com `auth.uid()`, sem acesso direto nem para `service_role`, valores em `numeric`. As tabelas e funções de cripto são anteriores às migrations, então `supabase/migrations/` sozinho não monta um banco vazio.

## Front-end

SPA estática (ADR-0001), com sessão só no navegador (ADR-0003): não há servidor Nuxt em produção.

- **Telas:** Início, Carteira (`importar`, `conferir`, `taxas`, `lancar`), Descobrir, `ativo/[market]/[symbol]`, Ordens, Notícias (com "Regras e impostos"), Placar e Perfil. O menu sai de `utils/nav.ts`.
- **Dados:** `useApi` (login e erros) dentro de `useApiData` (estados e cópia no aparelho), mostrado por `<DataState>`, um por bloco. `useHoldings` junta bolsa, renda fixa e fundos; `useNotifications` alimenta o sino.
- **Componentes comuns** antes de criar um novo: `docs/design/componentes-v5.md`, visíveis em `/amostra` com `pnpm dev`.
- **Cor** só por token (`assets/css/tokens.css`) e, por classe de ativo, só por `classFill`.
- **Avisos de regra:** um JSON por aviso em `content/mudancas/`. Só `"approved": true` publica, e quem aprova é o mantenedor.
- **`types/openapi.d.ts` é gerado.** Mudou a API, regenere como em `web/README.md`; o CI confere.
- **Chave do Supabase:** o site só aceita a pública, garantido por `config/supabase-key.ts`.

## Agent skills

### Issue tracker

Issues live in GitHub Issues on `gabriel-castro-dev/crypto-forecasting-app`, managed via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical triage roles, each label string equal to its name. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `CONTEXT.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### UI/UX

Para qualquer implementação, revisão ou alteração visual do front-end, leia `docs/design/Design.md` (v5) por inteiro e `docs/design/componentes-v5.md`. O `Design.md` é a única fonte normativa de UI/UX; as imagens aprovadas ficam em `docs/design/mockups/v5/final/` e `mockups/v5/noticias/`.
