# Como executar uma fase

Cada fase é executada nesta ordem, sem pular etapa. **Uma etapa só começa quando a anterior foi entregue e aprovada pelo mantenedor.**

| Etapa | Quem | Entrega |
|---|---|---|
| 1. Plano | agente de planejamento | documento da fase, com escopo e critérios de aceite |
| 2. Design | agente **só de design** | telas em claro e escuro, desktop e celular, com todos os estados; atualização do `Design.md` |
| 3. Back-end | agente de back-end | banco, jobs e API, com OpenAPI exportado |
| 4. Front-end | outro agente, de front-end | telas ligadas à API real |
| 5. Fechamento | agente de revisão | revisão, testes e documentos atualizados |

Se o design pedir um dado que o plano não previu, o plano é corrigido antes do back-end começar.

## Skills por etapa

| Etapa | Skills |
|---|---|
| Design | `impeccable`, `redesign-existing-projects`, `dataviz`, `design:ux-copy`, `design:accessibility-review` |
| Back-end | `mattpocock-skills:tdd`, `mattpocock-skills:codebase-design`, `owasp-security`; `threat-modeling` quando houver dado pessoal, chave ou ordem |
| Front-end | `nuxt`, `vue-best-practices` |
| MCP | `anthropic-skills:mcp-builder`, `auditing-mcp-servers` |
| Fechamento | `code-review` |

## Leitura obrigatória

`AGENTS.md`, `CONTEXT.md`, os ADRs citados no plano e, para qualquer tela, `docs/design/Design.md` por inteiro.

## Regras de arquitetura

1. Fonte de dados e corretora entram por **adaptador**. Nada fora dele conhece o fornecedor.
2. Ações e cripto usam o mesmo modelo de ativo, cada mercado com seu calendário.
3. Ordem simulada, preparada e real passam pelo mesmo fluxo.
4. Instantes em UTC no banco, horário de Brasília na tela. Pregão da B3 é data, sem hora.
5. As tabelas atuais de cripto ficam intactas até a migração ser testada.
6. Dado de pessoa é protegido por RLS com `auth.uid()`. A API usa o token da pessoa, nunca a `service_role`.
7. Imports sem efeito colateral e testes sem rede, como já é hoje.

## Pronto quando

- `uv run pytest`, `uv run ruff check .` e `uv run ruff format --check .` passam em `back-end/`.
- `pnpm lint`, `pnpm typecheck` e `pnpm test` passam em `front-end/`.
- OpenAPI e `openapi.d.ts` foram regenerados quando a API mudou.
- Todos os critérios de aceite da fase foram verificados, com o resultado anotado no plano.
- Termo novo está no `CONTEXT.md`. Decisão difícil de reverter tem ADR.
