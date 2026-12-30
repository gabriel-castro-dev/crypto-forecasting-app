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

- [ ] Preferências ganham `theme` (`system | light | dark`), `default_market` (`b3 | crypto`) e `advanced_mode`, sem quebrar documentos antigos.
- [ ] Rota de listas do Descobrir, calculada das barras diárias.
- [ ] Leitura do dia aceita o mercado como parâmetro, com texto e cache próprios para B3.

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
