# Conta de demonstração

31/12/2026 · **Plano para aprovação**, sem desenho nem código · Branch `feat/demonstracao`

## Objetivo

Quem chega pelo LinkedIn quer ver o app antes de criar conta, e quase ninguém envia o próprio extrato para um site que acabou de conhecer. Um clique em "Ver demonstração" abre o app inteiro com uma carteira inventada. A pessoa navega por tudo, não grava nada e é convidada, sem insistência, a criar a conta dela ou a falar com o mantenedor.

O cadastro continua aberto.

## Decisões

| # | Decisão | Motivo |
|---|---|---|
| 1 | A demonstração vive **no próprio site**, com respostas prontas. Não usa login, API nem banco | abre na hora, mesmo com a API dormindo; não há senha compartilhada para alguém trocar, nem conta para apagar |
| 2 | O corte fica em `useApi`: em demonstração, o cliente recebe um `fetch` que responde com os dados inventados. As telas não sabem que é demonstração | `createApiClient` já aceita `fetchImpl`. Nenhuma tela é duplicada, e o que a pessoa vê é o app de verdade |
| 3 | Todo pedido que não é leitura é recusado **em um lugar só**, no cliente de demonstração, sem sair do navegador | é a garantia de "não grava nada", e vale também para telas futuras |
| 4 | Botão que grava abre o convite: "Na demonstração nada é salvo. Crie sua conta para usar com os seus dados." | melhor do que um erro, e aparece quando a pessoa já quis fazer algo |
| 5 | Dados carregados só ao entrar na demonstração (`import()`) | quem tem conta não baixa esse peso |
| 6 | As datas são calculadas a partir do último pregão, e não fixas | dado de dezembro visto em março parece app abandonado |
| 7 | Selo permanente "Demonstração: valores inventados", com "Criar conta" e "Sair" | ninguém confunde com cotação de verdade |
| 8 | Endereço próprio, `/demonstracao`, que liga o modo e leva ao Início | dá para pôr o link direto no post |

## O que muda na proteção das páginas

Hoje o módulo do Supabase manda para `/login` quem não tem sessão. Ele não conhece a demonstração. A regra passa a ser nossa, em `web/app/middleware/`: entra quem tem sessão **ou** está em demonstração. O modo fica em `sessionStorage`, termina ao fechar a aba e **nunca** cria sessão falsa do Supabase. Entrar com uma conta de verdade desliga o modo e limpa os dados, pelo mesmo caminho que hoje separa duas contas (`account-guard`).

## Dados

- Ponto de partida: as respostas dos testes, em `web/test/e2e/*-data.ts`, que já seguem os tipos da API.
- Uma pessoa, uma história coerente: o total do Início é a soma da Carteira, os proventos batem com os ativos, e o aviso do sino leva a algo que existe. Um teste confere as somas.
- Cobre as 39 leituras que o site faz hoje. Um teste falha quando uma tela pede algo que a demonstração não responde, para ela não quebrar em silêncio.
- Notícias inventadas não levam o nome de um jornal real nem link. Regras e impostos usam os avisos verdadeiros, que já são arquivos do site.
- Preço de cripto ao vivo fica desligado: nada sai para fora.

## Falar com o mantenedor

Um link no convite e na página de Privacidade. **Falta decidir o canal.** Recomendação: o perfil do LinkedIn, de onde as pessoas vêm e que não expõe e-mail.

## Tarefas

1. Regra de entrada própria, com os testes que já existem passando sem mudança.
2. Modo de demonstração e cliente que recusa gravação.
3. Dados da pessoa inventada, com o teste das somas.
4. Teste que percorre todas as telas, em computador e celular, sem nenhum pedido para fora.
5. Selo, convite e link de contato, conforme o desenho aprovado.
6. "Ver demonstração" na tela de entrar, na versão escolhida em `design/entrada`.

O desenho cobre o selo, o convite e o botão da entrada; o resto do app não muda. Ele espera a escolha da tela de entrar, porque o botão mora nela.

## Pronto quando

- Um clique abre o Início com a carteira inventada, sem conta e com a API fora do ar.
- Nenhuma ação grava ou envia dados, e todas dizem por quê.
- Entrar com a conta de verdade depois da demonstração não mostra nada dela.

## Depende do mantenedor

1. Aprovar este plano.
2. Escolher o canal de contato.
