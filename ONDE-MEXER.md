# Onde mexer

O mapa do projeto. Ache o que você quer mudar, abra o arquivo e rode o teste ao lado. Como preparar o computador e enviar a mudança: [CONTRIBUTING.md](CONTRIBUTING.md).

## Como as partes conversam

```mermaid
flowchart LR
    pessoa([Pessoa]) --> site["Site<br/>web/"]
    site -->|login| banco[("Banco e login<br/>Supabase")]
    site -->|pedidos| api["API<br/>server/app"]
    api -->|em nome da pessoa| banco
    api -->|preferências| firebase[("Firebase")]
    fontes["Fontes públicas<br/>B3, CVM, Yahoo, jornais"] --> coletas["Coletas e previsões<br/>server/jobs.py"]
    coletas -->|agendadas no GitHub| banco
```

A regra principal: **as coletas escrevem os dados de mercado, e a API lê**. A API só grava o que é da pessoa, usando o login dela.

## Quero mudar X, começo por aqui

Os testes de `server/` ficam em `server/tests/`; os de `web/`, em `web/test/`.

### Site

| Quero mudar | Comece por | Teste | Explicação |
|---|---|---|---|
| Início | `web/app/pages/index.vue`, `components/home/` | `e2e/inicio.spec.ts` | [Design, 6](docs/design/Design.md#6-início) |
| Carteira | `web/app/pages/carteira/index.vue`, `components/holdings/` | `e2e/carteira.spec.ts` | [Design, 7](docs/design/Design.md#7-carteira) |
| Página de um ativo | `web/app/pages/ativo/[market]/[symbol].vue`, `components/asset/` | `e2e/ativo.spec.ts` | [Design, 8](docs/design/Design.md#8-outras-telas) |
| Envio de arquivos | `web/app/pages/carteira/importar.vue`, `components/import/` | `e2e/importar.spec.ts` | [Design, 8](docs/design/Design.md#enviar-e-conferir-arquivos) |
| Notícias | `web/app/pages/noticias.vue`, `components/news/` | `e2e/noticias-tela.spec.ts` | [Design, 8](docs/design/Design.md#notícias-noticias) |
| Ordens | `web/app/pages/ordens/`, `components/order/` | `e2e/ordens.spec.ts` | [Design, 8](docs/design/Design.md#ordens-simulado-e-real) |
| Menu | `web/app/utils/nav.ts` | `unit/navigation.test.ts` | [Design, 3](docs/design/Design.md#3-navegação) |
| Um componente comum | `web/app/components/` | `e2e/amostra.spec.ts` | [Componentes](docs/design/componentes-v5.md) |
| Cores e tamanhos | `web/app/assets/css/tokens.css` e a cópia em `docs/design/prototypes/v5/final/` | `e2e/amostra.spec.ts` | [Design, 2](docs/design/Design.md#2-linguagem-visual) |
| Um texto | o `.vue` da tela ou `web/app/utils/` | procure o texto em `web/test/` | [Design, 10](docs/design/Design.md#10-textos) |
| Aviso de imposto ou regra | `web/app/content/mudancas/` | `unit/rule-changes.test.ts` | [Como aprovar](docs/fases/2026-12-30-fase-6-mudancas-e-imposto.md#como-aprovar-um-aviso) |

### API e regras

| Quero mudar | Comece por | Teste | Explicação |
|---|---|---|---|
| Uma rota | `server/app/controllers/` | `test_*_api.py` do assunto | [server/README](server/README.md#criar-uma-rota) |
| Quantidade, preço médio | `server/app/portfolio/ledger.py` | `portfolio/test_ledger.py` | [Fase 3](docs/fases/2026-12-28-fase-3-carteira.md) |
| Rendimento, CDI e Ibovespa | `server/app/portfolio/performance.py` | `portfolio/test_performance.py` | [Fase 3](docs/fases/2026-12-28-fase-3-carteira.md) |
| Total, meses e projeção | `server/app/portfolio/wealth.py`, `projection.py` | `portfolio/test_wealth.py`, `test_projection.py` | [Patrimônio](docs/fases/2026-12-30-patrimonio-e-avisos.md) |
| Vendas e imposto | `server/app/portfolio/sales_tax.py` | `portfolio/test_sales_tax.py` | [Fase 6](docs/fases/2026-12-30-fase-6-mudancas-e-imposto.md) |
| Renda fixa | `server/app/portfolio/fixed_income.py` | `portfolio/test_fixed_income.py` | [ADR 14](docs/adr/0014-renda-fixa-na-carteira.md) |
| Fundos | `server/app/portfolio/funds.py` | `portfolio/test_funds.py` | [Fundos](docs/fases/2026-12-30-fase-3-fundos.md) |
| Leitura do Excel da B3 | `server/app/portfolio/b3_format.py`, `b3_statement.py` | `portfolio/test_b3_statement.py` | [Fase 3](docs/fases/2026-12-28-fase-3-carteira.md) |
| Leitura do PDF do Inter | `server/app/portfolio/inter_funds.py` | `portfolio/test_inter_funds.py` | [Fundos](docs/fases/2026-12-30-fase-3-fundos.md#leitura-do-pdf) |
| Avisos do sino | `server/app/services/notifications_service.py` | `portfolio/test_notifications.py` | [Patrimônio e avisos](docs/fases/2026-12-30-patrimonio-e-avisos.md) |
| Ordens simuladas | `server/app/orders/` | `orders/` | [ADR 11](docs/adr/0011-fluxo-unico-de-ordens.md) |

### Dados, banco e publicação

| Quero mudar | Comece por | Teste | Explicação |
|---|---|---|---|
| Jornais lidos | `server/app/news/config/sources.yml` | `news/test_news_sources.py` | [Fase 9](docs/fases/2026-12-30-fase-9-sentimento.md) |
| Assunto de uma notícia | `server/app/news/config/topics.yml` | `news/test_topics.py` | [Como o assunto é escolhido](docs/fases/2026-12-30-fase-9-sentimento.md#como-o-assunto-é-escolhido) |
| Fonte de preços ou proventos | `server/app/market_data/ports.py`, `providers/` | `test_market_data.py`, `test_b3_events.py` | [ADR 6](docs/adr/0006-fontes-gratuitas-com-adaptadores.md) |
| O que uma coleta faz | `server/jobs.py`, `server/app/ingestion/` | `test_b3_ingestion.py` | [server/README](server/README.md#coletas-e-horários) |
| Horário de uma coleta | `.github/workflows/*_jobs.yml` | não há | comentários do próprio arquivo |
| Previsão da B3 | `server/app/ml/b3/` | `ml/test_b3_*.py` | [Experimentos](docs/ml/experiments.md) |
| Previsão de cripto | `server/app/ml/` | `ml/` | [ADR 4](docs/adr/0004-ml-global-multi-horizonte.md) |
| Banco | arquivo **novo** em `supabase/migrations/`; nunca mude um antigo | `database/` | [server/README](server/README.md#mudar-o-banco) |
| Desenho de uma tela | `docs/design/Design.md` | não há | [docs/design](docs/design/README.md) |
| Verificações do PR | `.github/workflows/ci.yml`, `ci-front.yml` | o próprio PR | [CONTRIBUTING](CONTRIBUTING.md#do-código-ao-pr) |
| Publicação | `web/vercel.json` (site), `render.yaml` (API), `publish-images.yml` (coletas) | não há | [ADR 12](docs/adr/0012-hospedagem-custo-zero-ate-ordens-reais.md) |

Tudo o que entra na `main` é publicado sozinho, menos as migrations: o mantenedor as aplica à mão.

## O caminho de um dado: do Excel da B3 até a tela

1. **Escolher o arquivo.** `web/app/pages/carteira/importar.vue` envia a planilha, por `composables/useImport.ts`, para `POST /portfolios/{id}/imports/preview`.
2. **Receber.** `controllers/uploads.py` confere login e tamanho. O arquivo fica só na memória.
3. **Ler.** `portfolio/b3_statement.py` acha as colunas e traduz cada linha, com os nomes de `b3_format.py`.
4. **Comparar.** `portfolio/importing.py` separa o que é novo do que já estava na carteira. Nada foi gravado.
5. **Conferir.** `components/import/ImportReview.vue` mostra o resultado e o motivo de cada linha que ficou de fora.
6. **Gravar.** Ao salvar, o arquivo vai de novo, para `/imports`, e o banco grava tudo de uma vez ou nada.
7. **Pôr preço.** A coleta `b3-daily` inclui os ativos novos na próxima rodada. Até lá, a API busca os fechamentos anteriores em uma fonte pública.
8. **Mostrar.** `GET /portfolios/{id}/wealth` junta bolsa, renda fixa e fundos, e `useHoldings.ts` monta a lista da Carteira.

## Boas primeiras contribuições

Limites reais do projeto, do menor para o maior. Comente em uma issue antes de começar, para ninguém fazer em dobro.

| Tarefa | Onde |
|---|---|
| Atualizar o título e a descrição em `/docs`, que ainda falam só de cripto | `server/app/main.py`, e [atualizar os tipos](web/README.md#tipos-da-api) |
| Incluir a coleta de notícias entre os agendamentos renovados | `.github/workflows/keepalive.yml` |
| Testar o site com leitor de tela e com zoom de 200% e relatar o que falha | não precisa programar |
| Escrever o SQL das nove tabelas antigas de cripto e das duas funções delas, para um Supabase novo funcionar | [desenho das tabelas](docs/archive/2026-08-readme-cripto.md#schema-do-banco-de-dados-supabase--postgresql) |
| Ler amortização e incorporação de juros da renda fixa, que hoje ficam como linha não lida | `server/app/portfolio/b3_format.py` |
| Trocar "Fato relevante" pelo título da CVM, que diz o assunto | `server/app/news/` |
| Incluir Fiagro no cadastro de ativos | `server/app/market_data/` |
| Ler o extrato de fundos de outro banco | siga `server/app/portfolio/inter_funds.py`, com PDF inventado no teste |

**Reservadas ao mantenedor, não comece:** detectar preço parado com volume zero (`server/app/market_data/quality.py`) e incluir o IPCA como índice.

## Onde está cada documento

- [README](README.md): o que o app faz e como usar.
- [server/README](server/README.md) e [web/README](web/README.md): como cada lado funciona por dentro.
- [CONTEXT.md](CONTEXT.md): o significado das palavras do projeto.
- [docs/adr/](docs/adr): por que cada decisão grande foi tomada.
- [docs/fases/](docs/fases/README.md): o plano e os limites conhecidos de cada parte.
