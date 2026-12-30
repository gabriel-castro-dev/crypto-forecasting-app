# A API e as coletas

Aqui fica todo o Python: a **API**, que o site consulta, as **coletas**, que buscam os dados de mercado, e os **modelos** de previsão. Preparar o computador: [CONTRIBUTING](../CONTRIBUTING.md). Achar um arquivo: [ONDE-MEXER](../ONDE-MEXER.md). O outro lado: [web/README](../web/README.md).

## Rodar a API

A partir desta pasta, com o `.env` na raiz do repositório:

```bash
uv sync
uv run fastapi dev
```

- http://localhost:8000/docs lista todas as rotas, com os campos de cada uma.
- http://localhost:8000/health responde sem login.

Só `SUPABASE_URL` e `SUPABASE_PUBLISHABLE_KEY` são obrigatórias, e [valores de mentira](../CONTRIBUTING.md#o-que-dá-para-fazer-sem-chave-nenhuma) bastam para abrir a documentação.

## As camadas

Um pedido desce por estas pastas de `app/`, cada uma com um papel:

| Pasta | Papel |
|---|---|
| `controllers/` | recebe o pedido, confere o login e devolve a resposta |
| `schemas/` | o formato do que entra e sai |
| `services/` | junta dados e regras para responder |
| `portfolio/`, `orders/` | as contas: posição, rendimento, renda fixa, fundos, imposto, ordens. Sem banco e sem internet |
| `repositories/` | a única parte que lê e grava no banco |
| `market_data/`, `news/`, `clients/` | conversam com o mundo de fora |
| `ingestion/` | o passo a passo de cada coleta |
| `ml/`, `feature_engineering/` | previsões e indicadores de cripto |

`controllers/deps.py` monta as peças de cada pedido. Importar um módulo nunca abre conexão: por isso os testes rodam sem nada configurado.

## Login e proteção dos dados

1. O site faz o login no Supabase e recebe um **token**, que vale por pouco tempo.
2. Ele manda o token em todo pedido: `Authorization: Bearer <token>`.
3. A API confere a assinatura do token e consulta o banco **em nome daquela pessoa**.
4. O banco tem regras por linha (RLS): cada um só enxerga o que é seu, mesmo se a API errar.

A chave secreta (`SUPABASE_KEY`) ignora essas regras. Só as coletas a usam, e ela **nunca** vai para a API.

## As rotas

Todas começam com `/api/v1`. O detalhe está em `/docs`.

| Assunto | Rotas |
|---|---|
| Ativos | `/assets`, `/assets/lists`, `/assets/{market}/{symbol}` e o que vem depois dela: preços, proventos, indicadores, previsão, sinais e notícias |
| Mercado | `/market/session`, `/market/indexes`, `/market/payouts`, `/quotes`, `/benchmarks/{code}`, `/news` |
| Carteira | `/portfolios` e, dentro de cada uma, `/wealth` (tudo), `/summary` (só bolsa), `/performance`, `/income`, `/risk`, `/sales-tax`, `/transactions`, `/imports` |
| Renda fixa e fundos | `/portfolios/{id}/fixed-income`, `/portfolios/{id}/funds`, `/funds` (busca) |
| Ordens | `/orders`, `/simulations` |
| Pessoa | `/notifications`, `/preferences`, `/account` |
| Previsões | `/forecasts` (cripto) e `/forecasts/scorecard` (placar) |
| Só cripto | `/symbols`, `/klines/{timeframe}`, `/features/{timeframe}`, `/tickers/24h`, `/freshness` |

Exemplo, com um token inventado (no PowerShell antigo, escreva `curl.exe`):

```bash
curl -H "Authorization: Bearer token-de-exemplo" "http://localhost:8000/api/v1/assets?q=petr&limit=5"
```

```json
{"detail": "Invalid or expired token"}
```

Com o token de uma sessão de verdade, vem a lista:

```json
[{"market": "b3", "symbol": "PETR4", "name": "Petrobras", "asset_class": "stock", "sector": null, "isin": null, "currency": "BRL", "forecast_enabled": true}]
```

## Erros

| Código | Quando | `detail` |
|---|---|---|
| 400, 413 | arquivo inválido ou grande demais | texto pronto para a tela |
| 401 | sem login, ou login vencido | texto |
| 404 | não existe, ou é de outra pessoa | texto |
| 409 | o pedido conflita com o que já existe | texto; às vezes com `code` |
| 422 | campo com formato errado | **lista**, um item por campo |
| 503 | falta aplicar uma migration, ou uma fonte não respondeu | texto |

O código entra no ar antes das migrations. Por isso, tabela que falta vira 503 só na rota que a usa, sem derrubar o resto. Isso é automático, em `controllers/errors.py`.

## Criar uma rota

O exemplo mais curto do projeto é o do CDI: `controllers/benchmarks.py`.

1. **Formato:** crie o modelo da resposta em `schemas/`. Campo que pode faltar é `Optional`.
2. **Dados:** crie a consulta em `repositories/`, em uma classe que herda de `BaseRepository`.
3. **Conta:** se houver regra, ponha em `services/` ou `portfolio/`, sem depender da API.
4. **Montagem:** em `controllers/deps.py`, crie a função que recebe o banco da pessoa (`SupabaseDep`) e o tipo `...Dep`.
5. **Rota:** em `controllers/`, com `dependencies=[Depends(get_claims)]` no `APIRouter`. Sem isso, a rota fica **aberta a qualquer um**. Arquivo novo entra também em `controllers/__init__.py`.
6. **Teste:** a resposta certa, a recusa sem login e o que acontece sem dados. Modelo: `tests/test_assets_api.py`.
7. **Site:** [atualize os tipos](../web/README.md#tipos-da-api). O PR não passa sem isso.

## Criar uma fonte de dados

Nada fora do adaptador sabe de onde o dado veio, então trocar de fonte é trocar um arquivo.

1. Confira se a fonte é **gratuita** e se os termos permitem o uso. Diga isso na issue.
2. Veja em `market_data/ports.py` (ou `news/ports.py`) o que a coleta espera receber.
3. Crie um arquivo em `providers/`. Use `get_json` ou `get_bytes`, de `market_data/http.py`, que já cuidam de tentativas e tamanho máximo. `providers/bcb.py` é um bom modelo.
4. Formato inesperado vira `MarketDataError`, nunca um dado pela metade.
5. Ligue a fonte em `jobs.py`.
6. Teste com uma resposta inventada, sem internet: veja `tests/test_market_data.py`.

Jornal novo por RSS não precisa de código: é uma entrada em `news/config/sources.yml`.

## Coletas e horários

Rodam no GitHub Actions, em `.github/workflows/`. Horário de Brasília; o GitHub costuma atrasar, às vezes por horas.

| Coleta | O que faz | Quando |
|---|---|---|
| `b3-daily` | preços da B3, CDI e Ibovespa; executa ordens simuladas. Depois, compara e publica as previsões | terça a sábado, 7h07 e 10h30 |
| `b3-events` | proventos, desdobramentos e calendário. A rodada da manhã também publica previsões | terça a sábado, 8h30; segunda a sexta, 18h40 |
| `funds` | cotas dos fundos | terça a sábado, 9h15 |
| `b3-universe` | escolhe os 150 ativos com previsão | primeiro dia de cada trimestre, 9h07 |
| `news` | manchetes e documentos oficiais | todo dia, 2h23, 17h23 e 20h23 |
| `hourly` | resumo de 24 horas de cripto | toda hora, no minuto 17 |
| `daily` | velas de cripto; depois, indicadores e previsões | todo dia, 21h11 |

Para rodar uma no seu computador:

```bash
uv run python jobs.py b3-daily
```

**Ela grava no banco do seu `.env`** e pede a `SUPABASE_KEY`. Use só um Supabase seu. Na primeira vez, rode `b3-universe` antes. Rodar de novo não duplica nada.

## Mudar o banco

1. Crie um arquivo novo em `supabase/migrations/`, com data e hora no nome: `AAAAMMDDHHMMSS_assunto.sql`. **Nunca mude um que já existe.**
2. Dado de pessoa: `user_id` com `auth.uid()`, RLS com política de dono e permissões só do necessário. `20261230200000_notifications.sql` é um modelo curto.
3. Dinheiro é `numeric`, nunca `float`.
4. Prove em `tests/database/` que uma pessoa não lê nem altera o que é de outra. Se for tabela nova, inclua o nome dela em `_NEEDED`, no `conftest.py`.
5. Diga no PR qual migration aplicar. O mantenedor faz isso à mão, depois do merge.

## Testes

```bash
uv sync --group ml
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Levam de um a quatro minutos, sem internet, banco nem `.env`. Só um arquivo: `uv run pytest tests/test_market_api.py`. Para corrigir a formatação: `uv run ruff format .`.

**Com banco local:** estes testes criam um Postgres descartável no [Docker](https://docs.docker.com/get-started/get-docker/), provam as regras de acesso e apagam tudo no fim. Sem a variável, são pulados.

```bash
INVESTCLARO_DB_TESTS=1 uv run pytest tests/database
```

No PowerShell: `$env:INVESTCLARO_DB_TESTS=1; uv run pytest tests/database`.

## Variáveis de ambiente

A lista comentada está em [.env.example](../.env.example), e as menos usadas em `config.py`. As que mais importam:

| Variável | Quem usa | Observação |
|---|---|---|
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | API e site | públicas |
| `SUPABASE_KEY` | coletas | **secreta** |
| `FIREBASE_CREDENTIALS_PATH` | API | arquivo de chave, **secreto**; só para as preferências |
| `API_CORS_ORIGINS` | API | endereços do site; o padrão é `http://localhost:3000` |
| `B3_PRICES_OF_THE_DAY` | API | deixe `false`: mostrar o preço do dia pede contrato com a B3 ([ADR 15](../docs/adr/0015-preco-atual-sem-gravar.md)) |
| `NEWS_AI_RESCUE` | coleta `news` | desligada; usa IA paga para achar manchetes que as regras perdem |
