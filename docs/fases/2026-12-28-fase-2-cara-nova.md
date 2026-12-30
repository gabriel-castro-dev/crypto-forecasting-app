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

- [ ] Cores em tokens para os dois temas. Hoje os tokens ficam só em `:root`, `colorMode` está desligado e as cores de gráfico estão em `utils/constants.ts`.
- [ ] Gráficos trocam de cor junto com o tema, sem recarregar.
- [ ] Tema aplicado antes da primeira pintura, sem piscar.
- [ ] Barra lateral recolhível no desktop, barra inferior no celular.
- [ ] Seletor Ações/Cripto lembrado entre visitas. Em página de ativo, quem manda é a URL.
- [ ] Redirecionar `/graficos`, `/previsoes`, `/mercado` e `/preferencias`, preservando `symbol` e `tf`.
- [ ] Nome novo na interface, nos títulos e nos e-mails de login.
- [ ] Espera da API adormecida (até cerca de 1 minuto) com mensagem clara.

## Critérios de aceite

- Todas as telas funcionam em claro e escuro, com contraste AA.
- Nenhum termo técnico sem explicação fora do modo avançado.
- Links antigos continuam funcionando.
- Uso completo por teclado e em tela de 360 px.
- Três pessoas que não conhecem o app dizem, em poucos segundos, o que o Início mostra.
