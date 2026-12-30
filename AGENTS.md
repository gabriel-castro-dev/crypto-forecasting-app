# AGENTS.md

## Direção atual (2026-12-28)

O app está virando um **copiloto de carteira para a B3** (ações, ETF, FII e BDR), com cripto como segundo modo. É público, de código aberto e não comercial. O nome novo é **Investclaro**; a troca na interface acontece na fase 2.

- **O que fazer e em que ordem:** `docs/ROADMAP.md`.
- **Como executar uma fase:** `docs/fases/README.md`. A ordem é fixa: plano, design, back-end, front-end. Não implemente antes de o plano e o design estarem aprovados.
- **Decisões:** ADRs 0005 a 0012. O 0008 altera o 0004, e o 0012 troca o Railway pelo Render grátis.
- **Custo:** preferir sempre a opção gratuita.
- O app informa e a pessoa decide: nunca escrever "compre" ou "venda", nunca enviar ordem sem confirmação.

O restante deste arquivo descreve o sistema **como está hoje**, ainda só de cripto.

## Contexto do projeto

App de **forecasting de criptomoedas**. O projeto nasceu como um pipeline local de ingestão que consumia a API da Binance, tratava os dados e exportava Excel para análise EDA no Power BI. Essa base evoluiu para a plataforma atual: coleta automatizada com persistência em banco, feature engineering para modelos de ML, e (em construção) uma API REST com autenticação e um dashboard web.

### Stack e hospedagem

| Componente | Tecnologia | Hospedagem | Status |
| :--- | :--- | :--- | :--- |
| Pipeline de coleta | Python 3.13 + `uv`, Docker | GitHub Actions (cron) | **Em produção** |
| Feature engineering | Python (pandas, TA-Lib), Docker | GitHub Actions (diário, após coleta) | **Em produção** |
| Banco de dados | Supabase (PostgreSQL) | Supabase Cloud | **Em produção** |
| API REST | FastAPI + Supabase Auth (JWT/JWKS, RLS) | **Render**, plano grátis (`render.yaml`; ADR-0012 — docs antigas citam VM/Railway) | v1 implementada; deploy em configuração |
| Preferências do usuário | Firestore via Firebase Admin SDK | Firebase (plano Spark) | **Em produção** |
| ML / Forecasting | Escada baseline→LightGBM→GRU (PyTorch), modelo global multi-horizonte (ADR-0004) | GitHub Actions (imagem `crypto-ml`; jobs `ml-forecast` diário e `ml-evaluate` semanal) | **Implementado (v1)** |
| Front-end | **Vue 3 + Nuxt 4 (SPA estática) + Nuxt UI v4/Tailwind v4 + Lightweight Charts v5** (não React) | **Vercel** (estático) | v1 funcional em `web/`; deploy pendente |

### Estado atual (2026-08)

`server/` (jobs, features, API FastAPI v1) e `web/` (dashboard Nuxt) existem. `server/main.py` é apenas um script de verificação de conectividade com a Binance; a API é `server/app/main.py`. Os pontos de entrada reais são:

- `server/jobs.py` — dispatcher CLI dos jobs de ingestão (`five-minutes` → orderbook tickers, `hourly` → ticker 24h, `daily` → klines 15m/1h/1d; exit 0/1/2), rodando em Docker via `.github/workflows/crypto_jobs.yml` (lendo `data-api.binance.vision`, o host público da Binance só para dados de mercado: sem chave, proxy ou VPN). A lógica vive em `app/ingestion/`.
- `server/app/feature_engineering/main.py` — orquestrador do pipeline de features: calcula indicadores técnicos por timeframe (15m/1h/24h) conforme `app/feature_engineering/config/features.yml` e aplica a política de retenção.
- `server/backfill_features.py` — backfill histórico em memória: busca klines da Binance por símbolo, calcula as features e persiste **só as features** (klines cruas apenas em `klines_1d`, que é permanente e guarda o target do ML). CLI: `--timeframe {15m,1h,1d}`, `--start-days`, `--symbols`. A lista fixa de símbolos vive em `server/app/feature_engineering/config/symbols.yml`.
- `server/app/ml/main.py` — CLI do pipeline de ML (`train-predict` → treina candidatos/gate/publica em `predictions`+`model_metrics`; `evaluate` → erro realizado + alarme de degradação; `backtest` → relatório econômico). Config em `app/ml/config/ml.yml`; dependências no grupo `ml` do pyproject (`uv sync --group ml`); decisões em `docs/adr/0004-ml-global-multi-horizonte.md`.

### Arquitetura do back-end

Camadas (Clean Architecture / 3-Tier):

```
main.py        → app FastAPI (create_app: CORS, routers, /health público)
controllers/   → rotas /api/v1 (symbols, klines/{tf}, features/{tf}, tickers/24h, forecasts, freshness, preferences, auth) + deps.py
                 (HTTPBearer → get_claims → client Supabase por request com JWT do usuário → RLS)
auth/          → verificação local de JWT do Supabase Auth (JWKS ES256/RS256, fallback HS256 opcional)
schemas/       → response models Pydantic (extra="ignore", indicadores nullable)
core/          → Timeframe (vocabulário único 15m/1h/1d, alias 24h, nomes de tabela)
clients/       → conexões externas (BinanceClient com call_with_retry + erros tipados, Supabase)
  └─ firebase/     → Firebase Admin SDK / Firestore (preferências do usuário; init lazy e idempotente)
services/      → transformação dos dados da Binance em DataFrames tipados (normalizador único de klines)
                 + firebase_identity.py (conta espelho no Firebase: uid = sub do Supabase, sem senha; custom token)
ingestion/     → jobs de ingestão: fetch no service + upsert no repository (erros propagam)
market_data/   → B3 (ADR-0006/0007): ports.py (interfaces), providers/ (um arquivo por fonte: yahoo, bcb, brapi),
                 calendar.py (pregões BVMF) e quality.py (validação e detecção de reajuste)
repositories/  → persistência pura no Supabase (klines, tickers, features, retenção)
                 + preferences_repository.py (Firestore: 1 doc por usuário, id = claims.sub)
feature_engineering/
  ├─ pipelines/    → orquestração por fonte (klines, orderbook, ticker_24hr)
  ├─ transforms/   → indicadores técnicos via registry (SMA, EMA, RSI, Bollinger, ATR…)
  ├─ downsample/   → resample 5min→1h, 1h→1d
  ├─ retention/    → limpeza programada por tabela
  └─ config/features.yml → features por timeframe + política de retenção
```

Fluxo de dados: Binance API → jobs de coleta → tabelas brutas no Supabase (`klines_*`, `ticker_24hr_history`, `orderbook_tickers`) → feature engineering → tabelas `features_*` (entrada dos modelos de ML). Coleta restrita ao top 20 ativos por volume 24h (exceto `ticker_24hr_history`).

### Comandos

```bash
cd server
uv sync                              # instalar dependências
uv run pytest                        # rodar testes
uv run python jobs.py daily          # rodar um job de ingestão localmente
uv run python jobs.py b3-universe    # escolher os 150 ativos da B3 (antes do primeiro b3-daily)
uv run python jobs.py b3-daily       # preços da B3, CDI e Ibovespa
uv run python -m app.feature_engineering.main   # pipeline de features
uv run fastapi dev                   # API (exige SUPABASE_PUBLISHABLE_KEY no .env)
```

**Pastas:** `server/` (Python), `web/` (Nuxt), `supabase/` (migrations) e um `.env` único na raiz, modelo em `.env.example`. O arquivo tem a chave secreta `SUPABASE_KEY`: o front só pode ler a pública, garantido por `web/config/supabase-key.ts`. Na Vercel, no Render e no Actions, cada serviço recebe apenas as variáveis dele.

Configuração via `.env` (Pydantic Settings em `server/config.py`, lazy via `get_settings()`): `SUPABASE_URL`, `SUPABASE_KEY`, `USE_TESTNET`, `BINANCE_PROXY` (opcional). `SUPABASE_KEY` é a service_role: só os jobs a usam, e a API não deve recebê-la. Imports não têm side effects — env vars só são exigidas quando um componente conecta de fato; a suíte de testes roda offline sem `.env`.

Seams de injeção (preparação para FastAPI + Supabase Auth): `BaseRepository(supabase=None)`, `BinanceMarketService(client=None)`, `get_supabase_client(settings=None)` — controllers vão injetar um client Supabase por request carregando o JWT do usuário (RLS).

Modelo de acesso no Supabase (migrations em `supabase/migrations/`, aplicadas em 2026-08-19): RLS ativo nas 9 tabelas de `public`; policy `authenticated_select` (`for select to authenticated using (true)`) em todas; `anon` sem grants nem policies (deny); escrita e a RPC `clean_old_data` só para `service_role` (o `SUPABASE_KEY` dos jobs). Event trigger `ensure_rls` habilita RLS automaticamente em toda tabela nova — ela nasce deny-all até receber uma policy explícita. Views de leitura da API (`symbols_with_tracking`, `ticker_24hr_latest`, 2026-08-26) usam `security_invoker = true` e grant SELECT só para `authenticated`/`service_role`, então as policies das tabelas base continuam valendo.

### Arquitetura do front-end (`web/`, Nuxt 4 — diretório `app/`)

SPA estática (`ssr: false`; ADR-0001): nenhum dado é pré-renderizado; a sessão Supabase vive só no navegador (supabase-js, fluxo implícito, `@nuxtjs/supabase` com `useSsrCookies: false`); a API recebe `Authorization: Bearer` (ADR-0003). Regra: nada de `window`/`localStorage` fora de `onMounted`/plugins `.client` (preserva migração futura para híbrido).

```
app/
  pages/        login · signup · confirm-email · confirm (callback) · forgot-password · reset-password · index (dashboard) · mercado
  layouts/      auth (card) · default (header + nav + barra inferior mobile)
  middleware/   guest (logado → /); o guard global vem do módulo supabase (redirectOptions)
  plugins/      auth-hash.client (captura #access_token&type= antes do supabase-js limpar o hash)
  composables/  useApi (openapi-fetch tipado; 401 → refreshSession → retry → signOut + /login?reason=expired)
                useMarketData (useSymbols/useKlines/useFeatures/useTickers24h via useAsyncData com chave reativa)
                useDashboardQuery (symbol/tf na URL) · useIndicatorPrefs (localStorage) · useFreshness (selo fresh/stale)
                useAuthActions (mensagens genéricas da ux-spec) · useUiState
  components/   SymbolSelector · TimeframeToggle · SnapshotBadge · chart/{ChartPanel,CandlestickChart.client,ChartSwatch}
                IndicatorToggles · Summary24hStrip · Tickers24hTable · MarketListMobile · EmptyState/ErrorState/ChartSkeleton · auth/*
  utils/        constants (timeframes, INDICATOR_DEFS com cores/traços) · format (pt-BR, UTC, "há X") · api-errors · chart-mapping · tickers
  types/        openapi.d.ts (GERADO por `pnpm api:types` — nunca editar) · api.ts (aliases Kline, FeatureRow, Ticker24h…)
  assets/css/   main.css — tokens visuais; a especificação normativa de UI/UX é docs/design/Design.md
```

Contrato da API: `web/openapi/openapi.json` é exportado por `server/scripts/export_openapi.py`; o job `openapi-types` do CI falha se o JSON ou `openapi.d.ts` ficarem para trás. Respostas são newest-first (o mapping reverte), indicadores `null` viram gaps (`WhitespaceData`), `detail` é string no 401 e array no 422, 5xx é texto — tudo normalizado em `utils/api-errors.ts`.

Comandos: `cd web && pnpm install && pnpm dev` (usa o `.env` da raiz); `pnpm lint && pnpm typecheck && pnpm test`; `pnpm generate` (estático em `.output/public`). Gráfico: Lightweight Charts v5 (`addSeries`, panes via `paneIndex`, `setStretchFactor`), sempre client-only (`.client.vue` + `<ClientOnly>`).

### Roadmap

Fases, dependências e ideias futuras em [docs/ROADMAP.md](docs/ROADMAP.md).

## Agent skills

### Issue tracker

Issues live in GitHub Issues on `gabriel-castro-dev/crypto-forecasting-app`, managed via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical triage roles, each label string equal to its name. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `CONTEXT.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### UI/UX

Para qualquer implementação, revisão ou alteração visual do front-end, leia `docs/design/Design.md` por inteiro. Ele é a única fonte normativa de UI/UX (a v3 vale até a v4 ser aprovada; ver `docs/design/2026-12-28-briefing-design-v4.md`); os PNGs atuais ficam em `docs/design/mockups/current/`.
