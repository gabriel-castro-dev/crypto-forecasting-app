# AGENTS.md

**Investclaro**: copiloto de carteira para quem investe no longo prazo na B3 (ações, ETF, FII e BDR), com cripto como segundo modo. Público, de código aberto e não comercial. Nasceu como previsor de cripto (`crypto-forecasting-app`) e mudou de direção em 28/12/2026.

- **O que fazer e em que ordem:** `docs/ROADMAP.md`. Estado mais recente em `docs/handoffs/`.
- **Como executar uma fase:** `docs/fases/README.md`. A ordem é fixa: plano, design, back-end, front-end.
- **Decisões:** `docs/adr/`. Os ADRs 0005 a 0013 são da virada; o 0008 altera o 0004.
- **Vocabulário:** `CONTEXT.md`.
- **Custo:** preferir sempre a opção gratuita.
- O app informa e a pessoa decide: nunca escrever "compre" ou "venda" como conselho, nunca enviar ordem sem confirmação. Facilidade de uso vem antes de recurso novo.

## Onde roda

| Componente | Tecnologia | Hospedagem |
|---|---|---|
| Site (`web/`) | Vue 3 + Nuxt 4, SPA estática, Nuxt UI v4, Tailwind v4, Lightweight Charts v5 | Vercel |
| API (`server/app/main.py`) | FastAPI, Supabase Auth (JWT/JWKS, RLS) | Render, plano grátis: `render.yaml` |
| Coletas e modelos (`server/jobs.py`, `server/app/ml/`) | Python 3.13 + `uv`, Docker | GitHub Actions (cron) |
| Banco e login (`supabase/`) | PostgreSQL | Supabase Free |
| Preferências | Firestore, pelo Firebase Admin SDK | Firebase Spark |

O merge na `main` publica site, API e imagens dos jobs. **Migration é aplicada à mão no Supabase, depois do merge.** Por isso, tabela ausente responde 503 só na rota afetada (`controllers/errors.py`) e não derruba job que já existia. A API gratuita dorme após 15 minutos sem uso.

## Servidor

```
controllers/   rotas /api/v1 + deps.py (Bearer → claims → client Supabase com o token da pessoa → RLS)
auth/          verificação local do JWT do Supabase
schemas/       modelos de resposta (Pydantic)
services/      regras que juntam repositories e cálculo (carteira, ordens, proventos, listas, previsão…)
repositories/  leitura e escrita no Supabase; Firestore nas preferências
portfolio/     cálculo puro da carteira: ledger (posição e preço médio), importação do Excel da B3,
               rentabilidade, proventos, risco e sales_tax (vendas do mês)
orders/        regras, estados, simulador e executores (ADR-0011)
market_data/   B3: ports.py (interfaces), providers/ (um arquivo por fonte), calendar.py, quality.py, splits.py
news/          coleta de manchetes e documentos oficiais e "por que mexeu?" (ADR-0013)
ingestion/     jobs de coleta e execução das ordens simuladas
feature_engineering/  indicadores de cripto e retenção
ml/            previsão de cripto (ridge, LightGBM, ensemble; scikit-learn)
ml/b3/         previsão da B3: faixa, risco e força relativa. cycle.yml diz o que foi aprovado no gate
```

Regras que valem sempre:

- Fonte de dados ou corretora entra por **adaptador**; nada fora dele conhece o fornecedor.
- A API usa a publishable key e o token da pessoa. A `SUPABASE_KEY` (service_role) é só dos jobs.
- Tabela de pessoa tem RLS por `auth.uid()`. Ordens só mudam por função SQL, porque o PostgREST é público. Modelos de ameaças em `docs/seguranca/`.
- Dinheiro e quantidade em `numeric`/`Decimal`. Nada de CPF, conta ou arquivo da pessoa em banco ou log.
- Instantes em UTC no banco, horário de Brasília na tela. Pregão da B3 é data, sem hora.
- Importar um módulo não tem efeito colateral, e os testes rodam sem rede e sem `.env`.
- Previsão publicada nunca é alterada. Sem modelo aprovado, publica a faixa histórica.

### Jobs

| Workflow | Quando | O que faz |
|---|---|---|
| `crypto_jobs.yml` | 5 min, hora e dia | `five-minutes`, `hourly`, `daily`, features, retenção e previsão de cripto |
| `b3_jobs.yml` | terça a sábado de manhã | `b3-daily` (preços, CDI, Ibovespa, ordens simuladas), `b3-events` (proventos, desdobramentos, setor, pregões), previsão da B3 (`python -m app.ml.b3.main b3-evaluate` e `b3-forecast`); `b3-universe` por trimestre |
| `news_jobs.yml` | três vezes por dia | `news` |

O Yahoo só publica o fechamento da B3 de madrugada, por isso a coleta é na manhã seguinte.

### Comandos

```bash
cd server
uv sync                      # --group ml para os modelos
uv run pytest                # INVESTCLARO_DB_TESTS=1 uv run pytest tests/database usa Docker
uv run ruff check . && uv run ruff format --check .
uv run fastapi dev           # http://localhost:8000/docs
uv run python jobs.py b3-daily
uv run python scripts/export_openapi.py ../web/openapi/openapi.json   # depois: pnpm api:types em web/
```

Configuração em um `.env` único na raiz (modelo em `.env.example`), lido por `server/config.py` e pelos scripts do `web/`. O arquivo tem a chave secreta `SUPABASE_KEY`: o site só lê a pública, garantido por `web/config/supabase-key.ts`. Na Vercel, no Render e no Actions, cada serviço recebe só as variáveis dele. **Rodar um job localmente grava no banco do seu `.env`.**

## Site

```
app/pages/        index (Início) · carteira/ (abas, importar, lancar, conferir, imposto) · descobrir · ativo/[market]/[symbol]
                  ordens/ (nova, [id], [id]/executada) · placar · mudancas/ · perfil/ (apagar) · entrada (login, signup…)
app/components/   compartilhados na raiz; por tela em asset/, portfolio/, import/, order/, discover/, changes/, auth/
app/composables/  useApi (Bearer, 401 → renova → login) · useApiData (estados e cópia no aparelho) · usePortfolio …
app/utils/        lógica pura e testada: formatos, textos, próximo passo, gráficos, nav.ts (itens de menu)
app/content/mudancas/   um JSON por aviso de regra; só `approved: true` vai para o site
app/types/openapi.d.ts  GERADO por `pnpm api:types`; nunca editar
```

- Antes de criar componente ou composable, leia "Base do site" em `docs/fases/2026-12-28-fase-2-cara-nova.md`.
- `ssr: false` (ADR-0001): nada de `window` ou `localStorage` fora de `onMounted` ou plugin `.client`.
- Tudo que é dinheiro fictício leva o selo "Simulado" e a classe `ic-sim`. Quem grava na carteira real chama `usePortfolioChanged()`.
- `pnpm dev`, `pnpm lint`, `pnpm typecheck`, `pnpm test` e `pnpm test:e2e` (Playwright, com API e login simulados; defina `E2E_PORT` se a 4173 estiver em uso).
- A Vercel publica só a `main`, e só quando `web/` mudou desde o último deploy que deu certo. Branches não têm prévia: o plano grátis permite 100 deploys por dia, e cada push contava um.

## Agent skills

### Issue tracker

Issues live in GitHub Issues on `gabriel-castro-dev/crypto-forecasting-app`, managed via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical triage roles, each label string equal to its name. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `CONTEXT.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### UI/UX

Para qualquer implementação, revisão ou alteração visual do front-end, leia `docs/design/Design.md` por inteiro. Ele é a única fonte normativa de UI/UX (v4, desde 30/12/2026). As telas ficam em `docs/design/mockups/v4/`, os protótipos e os tokens em `docs/design/prototypes/v4/`, e a marca em `docs/design/brand/`.
