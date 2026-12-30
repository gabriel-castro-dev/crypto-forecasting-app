<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/design/brand/horizontal-escuro.svg">
    <img src="docs/design/brand/horizontal-claro.svg" alt="Investclaro" width="340">
  </picture>
</p>

<p align="center">Veja o que você tem, o que mudou e o que pode acontecer com seus investimentos.</p>

[![CI](https://github.com/gabriel-castro-dev/crypto-forecasting-app/actions/workflows/ci.yml/badge.svg)](https://github.com/gabriel-castro-dev/crypto-forecasting-app/actions/workflows/ci.yml)

O **Investclaro** é um copiloto de carteira para quem investe no longo prazo na B3, em ações, FIIs, ETFs e BDRs, com cripto como segundo modo. É gratuito, de código aberto e não comercial.

![Tela inicial, com dados de exemplo](docs/design/mockups/v4/inicio-desktop-claro.png)

## O que ele faz

- **Carteira:** importa o Excel da Área do Investidor da B3 ou aceita lançamento à mão. O arquivo é lido e descartado.
- **Desempenho:** compara com o CDI e o Ibovespa, mostra proventos a receber e quanto cada ativo pesa.
- **Faixa provável:** mostra entre quais preços o ativo deve estar em 1 semana, 1 mês e 3 meses, e um placar público de quantas vezes isso acertou.
- **Ordens:** simula com dinheiro fictício ou prepara os dados para você digitar na corretora. Nenhuma ordem real é enviada.
- **Notícias:** manchetes e documentos oficiais ligados aos ativos, com link para a fonte.
- **Mudanças:** avisos sobre impostos e regras, sempre com a fonte oficial.

O app informa, e a decisão é sua. Ele não recomenda compra nem venda.

## Como é feito

| Parte | Tecnologia | Onde roda |
|---|---|---|
| Site | Nuxt 4, Vue 3, Tailwind | Vercel |
| API | FastAPI | Render |
| Coletas e modelos | Python, scikit-learn, LightGBM, CatBoost | GitHub Actions |
| Banco e login | PostgreSQL com RLS | Supabase |
| Preferências | Firestore | Firebase |

Os dados vêm de fontes públicas e gratuitas: Yahoo Finance, B3, CVM, FNET, Banco Central, brapi, Binance e veículos de notícia por RSS. Os preços são os do último fechamento, não em tempo real.

```
server/     API, coletas, modelos e testes (Python)
web/        site (Nuxt)
supabase/   migrations do banco
docs/       roadmap, planos, decisões (ADR) e design
```

## Rodar no seu computador

Você precisa de [uv](https://docs.astral.sh/uv/), Node 22 ou mais novo com [pnpm](https://pnpm.io/), e um projeto no Supabase com as migrations de `supabase/migrations/` aplicadas em ordem. As tabelas de cripto são anteriores às migrations; o schema delas está no [README antigo](docs/archive/2026-08-readme-cripto.md).

1. Copie `.env.example` para `.env`, na raiz, e preencha. **A `SUPABASE_KEY` é secreta e só os jobs a usam.**
2. API, em http://localhost:8000/docs:
   ```bash
   cd server
   uv sync
   uv run fastapi dev
   ```
3. Site, em http://localhost:3000:
   ```bash
   cd web
   pnpm install
   pnpm dev
   ```
4. Dados da B3 (gravam no banco do seu `.env`):
   ```bash
   cd server
   uv run python jobs.py b3-universe
   uv run python jobs.py b3-daily
   uv run python jobs.py b3-events
   ```

Os testes rodam sem banco e sem internet: `uv run pytest` em `server/`; `pnpm test` e `pnpm test:e2e` em `web/`.

## Participar

Sugestões e problemas são bem-vindos nas [issues](https://github.com/gabriel-castro-dev/crypto-forecasting-app/issues). Não publique senha, chave, CPF nem extrato. Antes de programar, leia o [AGENTS.md](AGENTS.md) e o [roadmap](docs/ROADMAP.md).

## Licença

[MIT](LICENSE).
