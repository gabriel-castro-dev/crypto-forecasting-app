# Como contribuir

Toda ajuda conta: relatar um problema, sugerir uma ideia, melhorar um texto ou programar. Para achar o arquivo certo, veja [ONDE-MEXER.md](ONDE-MEXER.md). Para conhecer o app, o [README](README.md).

## Sem programar

- **Algo deu errado?** [Abra uma issue](https://github.com/gabriel-castro-dev/crypto-forecasting-app/issues/new/choose) e escolha **Problema**. Diga o que aconteceu e como repetir.
- **Tem uma ideia?** Escolha **Sugestão** e conte o que você quer conseguir fazer. Antes, veja se ela já está no [roadmap](docs/ROADMAP.md).

**As issues são públicas.** Não envie o que está em [O que nunca enviar](#o-que-nunca-enviar). Se o problema é na leitura de um arquivo, copie só o cabeçalho das colunas e invente os valores.

## Preparar o computador

Funciona em Windows, Linux e Mac. Instale:

1. [Git](https://git-scm.com/downloads);
2. [uv](https://docs.astral.sh/uv/getting-started/installation/), que baixa o Python certo sozinho;
3. [Node.js 24](https://nodejs.org/en/download);
4. [pnpm](https://pnpm.io/installation).

Faça um [fork](https://github.com/gabriel-castro-dev/crypto-forecasting-app/fork), clone o seu e crie o arquivo de configuração:

```bash
git clone https://github.com/SEU-USUARIO/crypto-forecasting-app.git
cd crypto-forecasting-app
cp .env.example .env
```

No Mac, se os testes de modelos reclamarem de `libomp`, instale com `brew install libomp`. O dia a dia do projeto é em Windows, e a verificação automática roda em Linux. O Mac ainda não foi testado: se algo falhar, conte em uma issue.

## O que dá para fazer sem chave nenhuma

Quase tudo. Os testes não usam internet, banco nem `.env`.

**Python (API, coletas, modelos)**, a partir de `server/`:

```bash
uv sync --group ml
uv run pytest
```

**Site**, a partir de `web/`:

```bash
pnpm install
pnpm test
pnpm exec playwright install chromium
pnpm test:e2e
```

O último comando monta o site e o abre em um navegador invisível, com login e API de mentira. É o jeito mais simples de trabalhar em telas.

**Abrir a API e os componentes.** Preencha o `.env` com estes valores de mentira:

```
SUPABASE_URL=https://example.supabase.co
SUPABASE_PUBLISHABLE_KEY=sb_publishable_exemplo
```

- A documentação da API abre em http://localhost:8000/docs, com `uv run fastapi dev` em `server/`. As rotas com dados respondem 401.
- Os componentes do site aparecem em `/amostra`: veja [como abrir sem Supabase](web/README.md#ver-os-componentes-sem-supabase).

## O que precisa de um Supabase seu

Entrar no site com uma conta de verdade, ver dados seus nas telas e rodar as coletas. O plano gratuito basta. **Nunca pedimos nem damos acesso ao banco de produção.**

**Só para entrar no site:** crie um projeto em [supabase.com](https://supabase.com/), preencha no `.env` a `SUPABASE_URL` e a `SUPABASE_PUBLISHABLE_KEY`, e siga [server/README.md](server/README.md) e [web/README.md](web/README.md). Sem as tabelas, as telas avisam que os dados ainda não estão disponíveis.

**Para ter carteira e dados da B3:** as migrations sozinhas **não montam um banco vazio**, porque as tabelas e funções de cripto nasceram antes delas. No SQL Editor:

1. Crie a tabela `klines_1d` com o trecho final de [supabase_stub.sql](server/tests/database/supabase_stub.sql), a partir de `create table klines_1d`. O resto desse arquivo é só para os testes.
2. Aplique, na ordem do nome, os arquivos de `supabase/migrations/` a partir de `20261229120000`, menos o `asset_daily_summary`. Sem ele, só as listas do Descobrir e o resumo do pregão ficam indisponíveis.
3. Para rodar as coletas, preencha também a `SUPABASE_KEY`, que é **secreta** e ignora todas as proteções do banco.

É a mesma montagem dos testes com banco local; em um projeto novo do Supabase ela ainda não foi conferida. A parte de cripto pede o SQL que falta: é uma das [boas primeiras contribuições](ONDE-MEXER.md#boas-primeiras-contribuições).

As preferências do Perfil usam o Firebase. Sem ele, o resto funciona e essa parte mostra erro.

Mexeu em migration ou em regra de acesso? Você não precisa do Supabase para testar: há [testes com banco local](server/README.md#testes), que só pedem o Docker.

## Do código ao PR

1. **Combine antes, se for grande.** Tela nova, tabela nova, fonte de dados nova ou mudança de regra: abra uma issue primeiro. Correção pequena pode ir direto.
2. **Crie um branch** a partir da `main`: `feat/`, `fix/` ou `docs/` e um nome curto.
   ```bash
   git switch -c fix/nome-curto
   ```
3. **Faça commits pequenos**, um assunto cada, em português: `tipo(área): o que muda`. Exemplos do histórico:
   ```
   fix(carteira): papel que só tem resgate no arquivo não some da renda fixa
   feat(api): cliente do Claude para respostas em formato fixo
   docs(design): só bolsa, prazo dos dividendos e taxa arredondada
   ```
   Tipos: `feat`, `fix`, `docs`, `test`, `ci`, `style`, `refactor`, `chore`.
4. **Rode as verificações** da parte em que você mexeu:

   | Mexeu em | Rode |
   |---|---|
   | `server/` | `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` |
   | `web/` | `pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm test:e2e` |
   | rota ou formato de resposta da API | os dois, depois de [atualizar os tipos](web/README.md#tipos-da-api) |

5. **Envie e abra o PR** para a `main`. Diga o que muda, como testou e o que ficou de fora. Em mudança de tela, inclua imagem no computador e no celular, só com dados inventados.

O GitHub repete essas verificações. No primeiro PR de alguém, elas podem esperar a liberação do mantenedor, que também revisa e faz o merge.

## O que nunca enviar

Em issue, commit, PR, teste ou imagem:

- senha, chave, token ou o arquivo `.env`;
- extrato, planilha da B3 ou PDF de banco, nem um pedaço deles;
- CPF, nome, número de conta, e-mail de outra pessoa;
- valores, quantidades ou códigos da carteira de alguém, inclusive a sua.

Para testar, use os arquivos inventados de `server/tests/portfolio/b3_files.py` e `inter_files.py`. Enviou uma chave sem querer? Troque a chave na hora: apagar o commit não basta.

## Regras do produto

- O app informa, e a pessoa decide. Nenhum texto diz "compre" ou "venda", e nenhuma ordem sai sem confirmação.
- Número sem data não entra na tela, e estimativa nunca vira promessa.
- Só fontes de dados e serviços gratuitos.
- Textos em português do Brasil, com palavras comuns.

## Usar IA

Pode. Você responde pelo que envia: leia tudo, entenda, rode os testes e corte o que sobra. Não cole dados de carteira em ferramentas de IA. Os commits levam só o nome de pessoas, sem linha de coautoria de IA. Se você usa um agente, ele deve ler o [AGENTS.md](AGENTS.md).

## Encontrou uma falha de segurança?

Não descreva a falha em uma issue, em um PR nem em um comentário. O projeto **ainda não tem um canal privado**. Por enquanto, abra uma issue que diga só "quero relatar uma falha de segurança", sem nenhum detalhe, e espere o mantenedor indicar por onde enviar.
