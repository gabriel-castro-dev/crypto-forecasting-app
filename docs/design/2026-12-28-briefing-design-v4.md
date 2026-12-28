# Briefing — Design v4

Para o agente de design da Fase 2. Este briefing **não substitui** o `Design.md` v3; quem o substitui é a v4, depois de aprovada pelo mantenedor.

## O que é o produto

Um copiloto de carteira para quem investe no longo prazo na B3, com cripto como segundo modo. A pessoa quer saber o que tem, o que mudou e o que pode acontecer, sem precisar ler gráfico técnico.

O nome está **a definir** e precisa existir antes de marca, logo e cores finais.

## O que muda em relação à v3

| v3 | v4 |
|---|---|
| Só escuro | Claro e escuro, seguindo o sistema, com botão para trocar |
| Navegação no topo | Barra lateral no desktop, barra inferior no celular |
| Ilustração e narrativa antes dos dados | O número que importa primeiro |
| Indicadores à vista | Indicadores no modo avançado |
| Horário UTC | Horário de Brasília |
| Impressionar | Ser lido rápido |

**Pode reaproveitar:** fonte Geist, Nuxt UI, Lightweight Charts, regras de acessibilidade e a honestidade sobre a data dos dados.

## Princípios

1. Uma pergunta por tela. No Início: "como está meu dinheiro?".
2. No máximo um gráfico na primeira dobra.
3. Todo número tem contexto: comparado a quê, desde quando.
4. Linguagem comum. "Oscila bastante", com o termo técnico em ajuda opcional.
5. Alta e baixa nunca dependem só de cor.
6. Simulado e real são impossíveis de confundir.
7. Informar sem mandar: nada de "compre", "venda" ou urgência.

## Telas a entregar

Início (com e sem carteira), Descobrir, página do ativo (simples e avançado), Perfil e login. A estrutura precisa prever Carteira, Ordens e Mudanças, que são desenhadas nas fases delas.

Para cada tela: claro e escuro, desktop e celular (360 px), e os estados carregando, vazio, erro, dado atrasado e API acordando.

## Decisões que o design precisa propor

- Paleta e cores de alta e baixa, considerando daltonismo e o costume brasileiro de verde e vermelho.
- Cores de gráfico validadas nos dois temas.
- Onde fica o seletor Ações/Cripto e o que muda visualmente entre os modos.
- Como mostrar uma faixa provável para quem nunca viu uma.

## Entrega

- `Design.md` v4 completo, com tokens dos dois temas.
- Imagens em `docs/design/mockups/v4/`. As da v3 só saem de `current/` depois da aprovação.
- Textos da interface revisados com `design:ux-copy`.
- Relatório de contraste e teclado com `design:accessibility-review`.

Apresentar **duas ou três direções** do Início antes de desenhar o resto.
