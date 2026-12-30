# Fase 2 — Cara nova

ADRs: 0001, 0002, 0005 · Etapas: plano, **design**, back-end, front-end, fechamento · Depende da Fase 1 e do nome do produto

## Objetivo

Deixar o app fácil de entender por quem não é técnico: abrir e saber em poucos segundos o que importa.

## Problemas de hoje

- O Início abre com uma ilustração sem dados e termos como "ATR 14 relativo". Nada é sobre a pessoa.
- Gráficos, previsões e mercado do mesmo ativo ficam em páginas separadas.
- Só existe tema escuro, e a navegação no topo parece site, não aplicativo.

## Telas

| Tela | Rota | Conteúdo |
|---|---|---|
| Início | `/` | resumo da carteira, o que mudou, próximos proventos; sem carteira, convite para começar |
| Carteira | `/carteira` | chega na Fase 3 |
| Descobrir | `/descobrir` | busca e listas simples: altas, baixas, mais negociados |
| Ativo | `/ativo/[market]/[symbol]` | preço, gráfico simples, previsão, proventos; indicadores no modo avançado |
| Ordens | `/ordens` | chega na Fase 5 |
| Perfil | `/perfil` | dados, tema, mercado padrão e integrações |

Item de menu só aparece quando a tela existe. Nada de "em breve" na navegação.

## Etapa de design

Seguir `docs/design/2026-12-28-briefing-design-v4.md`. Entrega: `Design.md` v4 e telas novas. Até a aprovação, a v3 continua valendo.

- [x] Primeira versão do pacote entregue em 30/12/2026: [Design.md v4](../design/Design.md), marca, protótipos e imagens.
- [x] Revisão de usabilidade aplicada em 30/12/2026.
- [ ] Aprovação do mantenedor.
- [ ] Levar para os planos das fases 2 a 5 os dados marcados como "Falta" na [seção 13](../design/Design.md#13-dados-por-tela).

## Etapa de back-end

- [x] Preferências ganham `theme` (`system | light | dark`), `default_market` (`b3 | crypto`) e `advanced_mode`, sem quebrar documentos antigos.
- [x] Rota de listas do Descobrir, calculada das barras diárias.
- [x] Leitura do dia aceita o mercado como parâmetro, com texto e cache próprios para B3.
- [x] Da [seção 13](../design/Design.md#13-dados-por-tela): busca nos dois mercados, `change_pct` e `volatility_level` no ativo e `/assets/{m}/{s}/indicators`. O `/freshness` da B3 vem com a fase 1.
- [x] Modelos gratuitos do OpenCode Zen trocados em 30/12/2026, conferidos na [lista pública](https://opencode.ai/zen/v1/models). A chamada real não foi testada, porque exige chave.
- [ ] Aplicar a migration `20261230100000_asset_daily_summary.sql`. Até lá, só `/assets/lists` e a leitura do dia da B3 respondem 503.

### Decisões do back-end (30/12/2026)

- **Resumo no banco.** A oscilação pede 12 meses de barras por ativo, cerca de 40 mil linhas, e o PostgREST devolve até 1.000 por resposta. A view `asset_daily_summary` faz a conta: 0,4 s com 200 ativos em um Postgres local.
- **Lista de um pregão só.** Vale o dia em que está a maioria dos ativos ou um mais novo. Quem parou de negociar sai, e uma coleta pela metade não esvazia a lista.
- **Piso de 1 milhão** nas altas e baixas vale na moeda do mercado: R$ na B3, USDT em cripto.
- **Oscilação** é o desvio padrão dos retornos diários de 12 meses, anualizado por 252 pregões (365 dias em cripto), com ao menos 60 retornos. Usa o preço ajustado por proventos; a variação do dia usa o fechamento.
- **Vela aberta de cripto fica fora** de `/bars`, do ativo, das listas e dos indicadores. A variação em cripto é a do último dia UTC fechado, não a das últimas 24 horas; essa continua em `/tickers/24h`.
- **Beta** contra o Ibovespa na B3 e contra o Bitcoin em cripto.
- **Leitura da B3** é guardada por pregão, não por dia. Texto com número fora do contexto, causa ou conselho é recusado antes do cache. Sem `market`, a rota responde cripto, como antes.

## Etapa de front-end

- [x] Cores em tokens para os dois temas.
- [x] Gráficos trocam de cor junto com o tema, sem recarregar.
- [x] Tema aplicado antes da primeira pintura, sem piscar.
- [x] Barra lateral recolhível no desktop, barra inferior no celular.
- [x] Seletor Ações/Cripto lembrado entre visitas. Em página de ativo, quem manda é a URL.
- [x] Redirecionar `/graficos`, `/previsoes`, `/mercado` e `/preferencias`, preservando `symbol` e `tf`.
- [x] Nome novo na interface e nos títulos.
- [ ] Colar no painel do Supabase os [e-mails de login](../emails-de-login.md) (mantenedor).
- [x] Telas de entrada e Perfil. Exportar e apagar conta chegam na fase 3.
- [x] Telas novas de Descobrir e Ativo.
- [ ] Tela nova de Início (junto com a fase 3).
- [x] Espera da API adormecida (até cerca de 1 minuto) com mensagem clara.

### Base do site

O que já existe em `web/app` para montar as telas. Só tokens: nenhuma cor escrita em componente.

| Precisa de | Use |
|---|---|
| Topo da tela, voltar, título e busca | `<ScreenHeader title back search>`, obrigatório em toda tela: no celular ele é a barra do topo. `hide-title` quando a tela abre com a resposta. `backTarget()` em `utils/nav.ts` dá a origem |
| Ler a API | `useApiData(chave, () => api.get(…))` + `<DataState :source>`: carregando, erro, 404 e 503 já resolvidos. `keepPrevious` ao trocar período ou filtro |
| Cópia no aparelho (Início e Carteira) | `useApiData(…, { copy: dados => dataDosPrecos })` + `<DataDate :source>`. Isolada por pessoa e apagada ao sair pelo plugin `account-guard` |
| API acordando | nada: `ServerWaking` já está no layout |
| De quando é o número | `<DataDate trade-date>` (fechamento) ou `updated-at` (cripto); `stale` e `sessions-behind` |
| Dinheiro, quantidade, variação | `<MoneyValue personal>`, `<PersonalNumber>`, `<ChangeValue>`; em texto, `utils/br-format.ts` |
| Ocultar valores | `<HideValuesButton>` e `useHiddenValues()`; `personal` já obedece |
| Próximo passo, erro, feito | `<AppNotice kind="next | error | done">`, botões no slot `actions` |
| Vazio e falha | `<EmptyState>`, `<ErrorState>` |
| Opções, abas, ajuda | `<SegmentedControl>`, `<LinkTabs>`, `<HelpTip term text>` |
| Lista de ativos | `<div class="ic-panel"><AssetRow …>` e `assetPath()` em `utils/assets.ts` |
| Botões | principal: `UButton`; secundário: `color="neutral" variant="outline"`; texto: `variant="ghost"`; apagar: `color="error" variant="outline"` |
| Classes | `ic-h1`, `ic-h2`, `ic-value`, `ic-meta`, `ic-panel`, `ic-link`, `num`; cores `bg-surface`, `bg-surface-2`, `text-toned`, `text-dimmed`, `border-line`, `text-link`, `bg-c1`…`c4`; ponto de 1100 px: `wide:` |
| Cor em gráfico | `useChartColors()` e `watch` com `applyOptions`; em SVG ou legenda, `chartColorVar('c1')` |
| Tabela em painel | classe `ic-table`; `data-left` alinha à esquerda |
| Linha com ícone e texto | `<InfoRow>` |
| Tela de outra fase | `useRouteExists('/rota')`: o botão aparece sozinho quando a rota entra |
| Código e nome do ativo | `assetLabel()` em `utils/asset-label.ts`: `ETHUSDT` vira ETH, Ethereum |
| Preferências | `usePreferences()`: `preferences` e `update({ advanced_mode: true })`, que grava sozinho |

- **Item de menu:** acrescentar em `MAIN_NAV`, em `utils/nav.ts`, no mesmo PR da rota.
- **Telas da v3:** resta só o Início provisório. Quem o substituir apaga `assets/css/legacy.css`, `components/home/MarketBand.vue`, `useHomeInsights`, `useForecasts`, `useMarketData`, `types/forecast.ts` e, em `utils/`, `forecast-mapping`, `insights`, `tickers` e `async-state` (só o tipo `AsyncStatus` continua, usado por `data-view`), com os testes deles.
- **Exportar e apagar conta (fase 3):** o lugar está marcado em `pages/perfil.vue`. Depois de apagar, chamar `signOut()`.
- **Testes de ponta a ponta:** `pnpm test:e2e` (na primeira vez, `pnpm exec playwright install chromium`). Importe `test` de `test/e2e/fixtures.ts`: a API falsa já vem ligada e nada sai para a internet. `await signedIn(page)` abre com sessão; `api.answers['GET /assets/lists'] = { … }` define a resposta, e `reply(503, { detail })` simula erro. Rota sem resposta definida devolve 404.

Decisões (30/12/2026):

- **503 com `detail` é "indisponível", não erro.** Outros 5xx e falta de rede são erro.
- **"Ligando o servidor" só depois de 14 minutos sem resposta.** O plano grátis desliga com 15 minutos parado; antes disso, demora é só rota lenta.
- **Escrita não se repete sozinha.** Só leitura tenta de novo quando o servidor volta.
- **Preferências salvam por opção.** O envio parte do que já está salvo, então telefone e avisos por e-mail, fora da tela, não se perdem.
- **Tema:** o aparelho aplica antes da primeira pintura; o da conta vale quando chega.
- **Mercado em Descobrir:** vale o endereço, depois a última escolha no aparelho, depois o Perfil. Mudar o padrão no Perfil anula a última escolha.
- **Gráfico do ativo** segue no Lightweight Charts (ADR 0002), sem arrastar nem aproximar. Um ponto por pregão até 1 ano e por semana em 5 anos; no modo avançado, vela diária em 1M, semanal em 6M e 1A, mensal em 5A. Os indicadores vêm de no máximo 800 sessões, então em 5A as linhas começam depois do preço.
- **Crédito do TradingView** em texto com link embaixo do gráfico, no lugar do logo dentro dele.
- **Ícones no pacote.** Antes, o site publicado buscava boa parte deles em `api.iconify.design`.

## Critérios de aceite

- Todas as telas funcionam em claro e escuro, com contraste AA.
- Nenhum termo técnico sem explicação fora do modo avançado.
- Links antigos continuam funcionando.
- Uso completo por teclado e em tela de 360 px.
- Três pessoas que não conhecem o app dizem, em poucos segundos, o que o Início mostra.
