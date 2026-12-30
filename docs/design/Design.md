# Investclaro: design v4

30/12/2026 · Substitui a [v3](archive/2026-08-23-design-v3.md). É a **única fonte de regras de interface**.

- Valores visuais: [`prototypes/v4/tokens.css`](prototypes/v4/tokens.css). Este documento explica o uso.
- Telas: [`mockups/v4/`](mockups/v4/) (imagens) e [`prototypes/v4/`](prototypes/v4/) (HTML navegável; abra `inicio.html`).
- Se imagem e texto divergirem, vale o texto. Os números das telas são **exemplos**.
- A faixa "Protótipo com dados de exemplo" não faz parte do app.

Sumário: [1 Princípios](#1-princípios) · [2 Início e próximo passo](#2-início-e-próximo-passo) · [3 Navegação](#3-navegação) · [4 Tokens](#4-tokens) · [5 Layout](#5-layout) · [6 Componentes](#6-componentes) · [7 Gráficos](#7-gráficos) · [8 Telas](#8-telas) · [9 Estados](#9-estados) · [10 Textos](#10-textos) · [11 Tarefas e passos](#11-tarefas-e-passos) · [12 Acessibilidade](#12-acessibilidade) · [13 Dados por tela](#13-dados-por-tela) · [14 Pesquisa](#14-pesquisa) · [15 Pronto quando](#15-pronto-quando) · [16 Ideias para depois](#16-ideias-para-depois)

## 1. Princípios

1. **Resposta antes do gráfico.** Toda tela abre com uma frase ou um número que responde à pergunta dela. No Início não há gráfico de linha.
2. **Uma próxima ação.** A tela mostra só o passo que faz sentido agora (seção 2). Sem pendência, o bloco some.
3. **Menos telas, menos passos.** Simular e preparar usam o mesmo formulário. A importação tem uma única tela de conferência.
4. **Linguagem comum.** Termo técnico só no modo avançado, ou com ajuda (`?`) ao lado.
5. **Todo número diz de quando é** e contra o que se compara.
6. **Alta e baixa têm sinal, seta e cor.** Nunca só a cor.
7. **Simulado não se confunde com real**: borda tracejada, selo "Simulado", verbo próprio ("Confirmar simulação") e abas separadas. Regras na seção 8.
8. **Informar sem mandar.** Nada de recomendação, urgência, confete ou contagem regressiva de mercado. "Comprar" e "Vender" só aparecem como operação escolhida pela pessoa.

## 2. Início e próximo passo

### Direções estudadas

| | Ideia | Decisão |
|---|---|---|
| A | Valor, o que mudou, o que vai receber e um próximo passo | **Escolhida** |
| B | [Painel](mockups/v4/direcao-b-painel-desktop-claro.png) com linha, divisão, proventos e risco | Descartada: repete a crítica de "só gráfico" e não diz o que fazer |
| C | [Lista de novidades](mockups/v4/direcao-c-novidades-desktop-claro.png) em ordem de data | Descartada: o valor da carteira fica escondido, e dia sem novidade deixa a tela vazia. A lista "O que mudou" veio dela |

A direção A responde "como está meu dinheiro?" na primeira linha e deixa o gráfico a um toque.

### Regra do próximo passo

Mostrar **no máximo um**, o primeiro que for verdade:

| # | Situação | Título | Ações |
|---|---|---|---|
| 1 | Sem carteira | Convite ocupa o topo da tela | Importar da B3 · Lançar à mão |
| 2 | Ordem preparada sem resposta | Você já executou esta ordem? | Já executei · Ver ordem |
| 3 | Ordem preparada que venceu, perguntada **uma única vez** | Esta ordem venceu. Você chegou a executar? | Já executei · Não executei |
| 4 | Mês fechado com ganho a apurar e prazo ainda aberto (fase 6) | Suas vendas de novembro tiveram ganho | Ver vendas · Já resolvi |
| 5 | Ativo não reconhecido deixado para depois | Um ativo precisa de você | Resolver |
| 6 | Desdobramento, grupamento ou bonificação que não está na carteira | O valor de MGLU3 pode estar errado | Conferir · Importar da B3 |
| 7 | Quantidade diferente da informada pela B3 | Uma quantidade não bate | Conferir |
| 8 | Último lançamento há mais de 45 dias e nenhuma ordem executada depois | Sua carteira mudou desde novembro? | Atualizar carteira · Não mudou |

"Não mudou" esconde o passo 8 por 45 dias. Dado atrasado **não** é próximo passo, porque a pessoa não pode resolver: aparece na linha de data (seção 9).

### O que mudou no seu dinheiro

Até 3 itens, nesta ordem, sem repetir ativo:

1. Provento anunciado ou pago desde o último pregão.
2. Ativo que mais pesou no resultado do dia, para cima ou para baixo, se passar de 0,1% da carteira.
3. Mudança de regra que pode afetar a carteira. No máximo uma; regras abaixo.
4. Fato relevante de ativo da pessoa, publicado desde o último pregão. No máximo um: o do ativo com maior peso.
5. Sinal novo em ativo que a pessoa tem: preço fora da faixa ou mudança de risco.

A ordem acima decide quem entra. Na tela, o que mais pesou no dia vem primeiro.

Nenhum item: "Nada importante mudou no último pregão."

**Notícias no Início (fase 9).** Entram nesta lista, sem bloco próprio ([mockup](mockups/v4/inicio-noticias-desktop-claro.png)):

- Se o ativo que mais pesou teve variação forte **e** há texto daquele período, a linha ganha "Veja o que saiu nesse dia." e abre a página do ativo em "Por que mexeu?".
- Fato relevante vira item próprio: "WEGE3 publicou um fato relevante". Abre a página do ativo, em Notícias e documentos.
- **Manchete de jornal nunca aparece no Início.** Notícia sem variação forte fica só na página do ativo.

Por quê: a pergunta do Início é sobre dinheiro, e a notícia só interessa ali quando ajuda a entender uma mudança. Um bloco próprio ficaria vazio na maioria dos dias, porque poucos ativos têm cobertura, e nos outros viraria lista de manchetes. O limite de 3 itens continua.

**Mudança de regra no Início (fase 6).** Entra nesta lista ([mockup](mockups/v4/inicio-mudanca-desktop-claro.png)), no máximo uma, e só se **tudo** for verdade:

- pode afetar a carteira: a pessoa tem ativo de um tipo listado no aviso;
- é nova para ela: não foi aberta neste aparelho e saiu há até 30 dias;
- a regra vai valer, ou começou a valer há até 30 dias quando o aviso foi publicado. Regra antiga publicada agora fica só em Mudanças.

Ela ocupa a terceira vaga, à frente do fato relevante e do sinal novo, porque aparece poucas vezes por ano e some ao ser aberta. Duas no mesmo período: a que começa a valer primeiro. Título do aviso na primeira linha; na segunda, "Regra nova em 01/01/2027. Pode afetar KNCR11 e HGLG11."; se já vale, "Regra nova desde 01/01/2027." Aviso corrigido conta os 30 dias da correção.

## 3. Navegação

| Item | Rota | Ícone Lucide |
|---|---|---|
| Início | `/` | `house` |
| Carteira | `/carteira` | `wallet` |
| Descobrir | `/descobrir` | `compass` |
| Ordens | `/ordens` | `receipt-text` |
| Perfil | `/perfil` | `user-round` |

- **Desktop:** barra lateral de 232 px. No rodapé dela, tema e Perfil (com o nome da pessoa). De 768 a 1099 px, só ícones, com 72 px e dica no foco e no ponteiro.
- **Celular (até 767 px):** barra inferior com os cinco itens. No topo, logo e busca; em tela interna, voltar e título.
- Item só aparece quando a tela existe. Nada de "em breve".
- **Voltar** leva à origem (Carteira, Descobrir ou Início). Ir a Simular, Preparar ordem ou Placar e voltar ao ativo não muda a origem dele. Aberta por link direto, a página do ativo volta para Descobrir.
- **Busca** no topo do Início e do ativo; tecla `/` no desktop. Procura nos dois mercados e mostra o tipo ao lado do nome.

**Seletor Ações/Cripto.** Fica só em Descobrir, onde muda o conteúdo. A escolha é lembrada; o Perfil define a que abre primeiro. Na página do ativo, vale a URL. Mudam apenas:

| | Ações | Cripto |
|---|---|---|
| Moeda | R$ | US$, com "Preço em dólar" no título |
| Variação | no último pregão | no último dia fechado, que termina às 21h de Brasília |
| Comparação | Ibovespa | Bitcoin |
| Prazos da faixa | 1 semana, 1 mês, 3 meses | 1, 3 e 7 dias, o que a previsão atual entrega; 5, 21 e 63 quando houver o modelo novo |
| Filtro por tipo e proventos | sim | não aparecem |
| Ordem | simular ou preparar | só simular |

**Código de cripto.** A tela mostra a moeda, não o par: "BTC, Bitcoin", nunca "BTCUSDT". Vale também em Ordens e no Voltar.

**A Carteira reúne só investimentos da B3 por enquanto.** A tela de importação diz isso. Na página de um ativo de cripto não há "Na sua carteira" nem "Preparar ordem".

**Mudanças (fase 6).** A barra inferior continua com cinco itens. A pessoa chega por quatro caminhos:

| Onde | Como |
|---|---|
| Desktop | item "Mudanças" na barra lateral, depois de Ordens, ícone `landmark` |
| Celular | linha "Mudanças nas regras" no topo do Perfil (`perfil-mudancas`), com "1 nova pode afetar sua carteira" quando houver |
| Início | item em "O que mudou", só quando for nova e puder afetar a carteira |
| Link direto | `/mudancas` e `/mudancas/{id}` podem ser compartilhados |

Por quê: é uma tela de poucas visitas por ano. Um sexto item apertaria os cinco que a pessoa usa sempre, e o Início já avisa quando importa.

**Sem aviso publicado, o item da barra lateral e a linha do Perfil não existem.** A lista de avisos vem no próprio site, então o menu sabe disso sem consultar a API e não pisca. Quem abrir `/mudancas` pelo endereço vê a tela vazia (`mudancas-vazia`).

**Lugares reservados**, sem nada visível até existirem:

- **Tom das notícias e Humor do mercado:** só existem se o sentimento passar no teste da fase 9. O tom entra no topo de Notícias e documentos, na página do ativo; o humor, em Descobrir, acima da lista, no modo Ações. Regras na seção 8.

**Redirecionamentos:** `/graficos` e `/previsoes` vão para `/ativo/crypto/{symbol}` (sem símbolo, para `/descobrir`); `/mercado` vai para `/descobrir?mercado=crypto`; `/preferencias` vai para `/perfil`. Preservar `symbol` e `tf`.

## 4. Tokens

Prefixo `--ic-`. No Nuxt, trocar `[data-theme="dark"]` por `.dark` e ligar o `colorMode` com preferência `system`. Aplicar o tema antes da primeira pintura.

### Cores

| Token | Claro | Escuro | Uso |
|---|---|---|---|
| `petrol` · `amber` · `paper` | `#0F3D4C` · `#F5B83D` · `#FAF8F3` | iguais | marca |
| `bg` | `#FAF8F3` | `#0B1D25` | página |
| `bg-nav` | `#F2EEE4` | `#08171E` | barras |
| `surface` | `#FFFEFB` | `#10272F` | painel, campo |
| `surface-2` | `#F4F0E7` | `#17323C` | cabeçalho de tabela, trilho, ponteiro, esqueleto |
| `border` | `#E1DBCD` | `#23414C` | divisória, só decorativa |
| `border-strong` | `#7C8D92` | `#6E8A94` | contorno de campo e botão |
| `text` · `text-2` · `text-3` | `#12303B` · `#475F68` · `#5C7179` | `#F3F0E8` · `#B4C4C9` · `#97ABB2` | principal · apoio · data e eixo |
| `primary` / `on-primary` | `#0F3D4C` / `#FAF8F3` | `#F5B83D` / `#0F2F3A` | botão principal |
| `primary-hover` | `#17546A` | `#FFCB61` | ponteiro |
| `link` | `#0C5F7C` | `#7CC8DF` | link e botão de texto |
| `selected` | `#E3EBEA` | `#1D3D48` | item atual do menu, aviso de "feito" |
| `focus` | `#0C5F7C` | `#F5B83D` | anel de foco |
| `notice-bg` / `-border` / `-text` | `#FDF1D6` / `#E8C77A` / `#6B4700` | `#2C2A1B` / `#6E5820` / `#F7D183` | próximo passo, dado atrasado |
| `up` | `#1A7547` | `#5CC893` | **só** alta |
| `down` / `-bg` / `-border` | `#B5362C` / `#FBE9E5` / `#E3A79F` | `#FF9184` / `#35211F` / `#7D4640` | baixa, erro e apagar |

No escuro, o botão principal é âmbar porque o petróleo some no fundo. No claro, o âmbar aparece no aviso e na marca, nunca como texto.

### Tipografia

Geist, já hospedada no projeto. Geist Mono sai da interface.

| Papel | Tamanho / linha | Peso |
|---|---|---|
| Valor principal | 44/48 px; celular 36/40 | 600, espaçamento `-0.03em` |
| Título da página (h1) | 28/34; celular 24/29 | 600 |
| Seção (h2) | 20/24 | 600 |
| Resposta (faixa, placar) | 20/26 e 24/31 | 600 |
| Corpo | 16/24 | 400 |
| Botão, menu, tabela | 15/22 | 400 a 600 |
| Data, ajuda, eixo | 13/20; eixo 12 | 400 |

Mínimo de 12 px, só no menu inferior, no eixo e na tecla de atalho. Colunas de números usam `tabular-nums`; o valor principal, não. Texto corrido com até 65 caracteres por linha.

### Forma e movimento

- Espaço em múltiplos de 4. Raio: 8 (opção interna), 10 (botão, campo), 16 (painel).
- Sombra só no que flutua: menu, dica, folha.
- Transição de 160 ms em cor, `transform` e opacidade. Sem animação de entrada, inclusive no gráfico. `prefers-reduced-motion` desliga tudo.

### Marca

Arquivos em [`brand/`](brand/). Símbolo redesenhado sobre o contorno do original, com desvio menor que 1 px na escala do PNG ([comparação](brand/comparacao-original-svg.png)).

| Arquivo | Uso |
|---|---|
| `horizontal-claro.svg` / `-escuro.svg` | barra lateral (36 px de altura), topo do celular (30), login (40) |
| `simbolo-claro.svg` / `-escuro.svg` | espaço quadrado, mínimo de 24 px |
| `favicon.svg`, `favicon-32.png` | aba do navegador; desenho simplificado |
| `icone-app.svg`, `icon-192/512.png`, `icon-maskable-512.png`, `apple-touch-icon-180.png` | manifesto e tela inicial |
| `simbolo-mono.svg` | uma cor, por `currentColor` |

Área livre em volta: um quarto da altura do símbolo. Não recolorir, inclinar nem pôr sombra. A letra vem da Outfit (licença OFL), convertida em curvas.

## 5. Layout

| Largura | Comportamento |
|---|---|
| ≥ 1100 | conteúdo de até 1208 px com margem de 40; duas colunas `1,75 : 1`, vão de 40 |
| 768 a 1099 | menu só com ícones; uma coluna; a tabela de posições esconde "Preço médio" e "No dia" |
| ≤ 767 | margem de 16; barra inferior; tabela vira lista de duas linhas |

- Painel com borda só para lista, tabela, gráfico e formulário de resumo. Valor, título e frase ficam direto no fundo. **Nunca painel dentro de painel.**
- Distância entre seções: 36 px; 28 no celular. Entre título e conteúdo: 12.
- **Ordem no celular, página do ativo:** preço e ações, Por que mexeu? (se houver), Faixa provável, Na sua carteira, gráfico, Sinais, Notícias e documentos, Proventos. A ordem do HTML deve ser esta, com a grade reposicionando no desktop, para o leitor de tela e o Tab seguirem a mesma sequência.

## 6. Componentes

Exemplos nos dois temas: [`componentes.html`](prototypes/v4/componentes.html).

| Componente | Base Nuxt UI | Regra |
|---|---|---|
| Botão principal | `UButton` solid | um por bloco; 44 px de altura |
| Botão secundário | `UButton` outline | borda `border-strong` |
| Botão de texto | `UButton` ghost | cor `link`; mesma altura |
| Botão de apagar | `UButton` outline, cor `down` | nunca preenchido |
| Opções (2 a 5) | `URadioGroup` com aparência de trilho | escolha única; troca na hora |
| Abas da Carteira | `UNavigationMenu` | são links (`?aba=`), com `aria-current="page"` |
| Chave | `USwitch` | muda na hora, com texto ao lado |
| Campo | `UFormField` + `UInput` | rótulo sempre visível; 48 px; ajuda embaixo |
| Escolher ativo | `UInputMenu` | busca por nome e código |
| Lista | própria | linha inteira clicável quando leva a algum lugar; seta à direita só no Início |
| Tabela | `UTable` | cabeçalho em `surface-2`; ordenável por botão no título |
| Aviso | `UAlert` | três tipos: próximo passo, erro, feito |
| Selo | `UBadge` outline | ícone + texto; "Simulado" com borda tracejada |
| Ajuda `?` | `UPopover` | abre com toque, clique e Enter; até duas frases |
| Linha de mudança | própria, sobre Lista | título inteiro, ativos que pode afetar, selo de data; seta à direita |
| Vendido contra o limite | própria | barra de 14 px em `c1`, com contorno; acima do limite, um traço marca onde ele fica. Texto embaixo diz "Dentro do limite" ou "Acima do limite". Sem verde, vermelho, porcentagem ou "quanto falta" |
| Linha de notícia | própria, sobre Lista | manchete inteira, sem cortar; embaixo, fonte e data; ícone `external-link` à direita. A linha toda é o link |
| Documento oficial | a mesma linha | ícone `file-text` e "Documento oficial" antes da fonte |
| Tom (futuro) | própria | rótulo, frase, três contagens com ícone e base; sem cor de alta ou baixa |
| Data do dado | própria | relógio + texto; atrasado troca por alerta em `notice-text` |

### Estados

| Estado | Botão | Campo | Linha ou opção |
|---|---|---|---|
| Ponteiro | principal: `primary-hover`; outros: `surface-2` | sem mudança | `surface-2` |
| Foco | anel de 2 px `focus`, afastado 2 px | igual | igual |
| Pressionado | `scale(.98)` | | |
| Selecionado | | | fundo `surface`, borda `border-strong`, peso 600 |
| Desligado | `surface-2`, `text-3`, borda `border` | igual | não usar; esconder a opção |
| Só leitura | | `surface-2`, sem borda forte | |
| Enviando | ícone girando + verbo ("Salvando…"), `aria-busy`, bloqueado | bloqueado | |
| Erro | volta ao normal; aviso acima | borda `down` de 2 px + ícone + frase | |

**Variação:** `▲ +1,12%`, `▼ −2,14%`, `0,00%` sem seta nem cor. Usar o sinal de menos `−` (U+2212). Sem dado: "Sem dado", nunca `0`.

| | Ocultar valores (ícone de olho) |
|---|---|
| Esconde | total e variação em reais; quantidade, preço médio e valor de cada posição, também em "Na sua carteira"; proventos da pessoa, recebidos e futuros; valores dentro de frases ("−R$ 101,88 na sua carteira"); total e saldo no resumo e na lista de ordens; carteira simulada; vendas, resultado e prejuízo em Vendas e imposto, com a barra trocada pela frase "Dentro do limite" ou "Acima do limite"; quantidades em "Uma quantidade não bate"; gráficos em reais, trocados por uma frase |
| Continua visível | porcentagens; preço de mercado; provento por ação ou cota; preço limite e quantidade que a pessoa acabou de digitar |
| Resumo da ordem | o botão principal vira **Mostrar valores**; depois do toque, revela aquele resumo e volta a confirmar. Ninguém confirma sem ver o total |

Texto oculto: `R$ ••••`, `US$ ••••` ou `••••`. Vale em todas as telas e fica salvo no aparelho. Exemplos: `inicio-oculto`, `carteira-oculto`, `ordem-nova-oculto`.

## 7. Gráficos

### Cores

| Token | Claro | Escuro | Quem usa | Traço em linha |
|---|---|---|---|---|
| `c1` | `#2691BF` | `#3AACC4` | Sua carteira · Ações · barras de uma série | contínuo, 3 px |
| `c2` | `#B28016` | `#D38914` | CDI · FIIs · média 20 | tracejado, 2 px |
| `c3` | `#533EB6` | `#7364DE` | Ibovespa ou Bitcoin · ETFs · média 50 | pontilhado, 2 px |
| `c4` | `#B13D73` | `#BF4A7F` | BDRs | |
| `line` | `#0F3D4C` | `#F3F0E8` | preço observado | contínuo, 2 px |
| `band` + `band-edge` | `c1` a 16% + `c1` | `c1` a 20% + `c1` | faixa provável | borda de 2 px |

A cor acompanha a série, não a posição: o CDI é sempre `c2`. Verde e vermelho só nas velas do modo avançado (alta vazada, baixa cheia).

Validação com o script da skill `dataviz` (todos os pares, contra `surface`):

| | Claro | Escuro | Mínimo |
|---|---|---|---|
| Pior par com daltonismo vermelho-verde (ΔE) | 11,7 | 11,8 | 8 |
| Pior par na visão comum (ΔE) | 21,2 | 19,5 | 15 |
| Contraste com o painel | ≥ 3,4:1 | ≥ 3,3:1 | 3:1 |

### Regras

- Título em frase com a conclusão: "Em 2026 sua carteira rendeu mais que o Ibovespa e menos que o CDI".
- Um eixo Y. Grade fina e contínua. Nome e valor na ponta da linha.
- Todo gráfico tem **Ver como tabela**, com os mesmos dados, no lugar do gráfico.
- Ponteiro e setas do teclado mostram data e valores no mesmo balão. Arrastar com o dedo faz o mesmo e não trava a rolagem vertical.
- Lightweight Charts não lê variável CSS: ler com `getComputedStyle` e reaplicar com `applyOptions` quando o tema mudar, sem recriar o gráfico.
- Barra de comparação com valor negativo: linha do zero no meio, negativa para a esquerda, mesma cor.

### Faixa provável

Para quem nunca viu uma. Três camadas, nesta ordem:

1. **Frase:** "Daqui a 1 mês, o preço deve estar entre R$ 35,90 e R$ 41,20". É o preço **no fim** do prazo, não o caminho até lá.
2. **Dez pontos:** "1 termina abaixo", "Em 8 de cada 10 casos, termina na faixa", "1 termina acima". É a definição dos quantis 10 e 90. Os pontos são contagem e não indicam preços prováveis; por isso ficam igualmente espaçados.
3. **Gráfico:** a mesma faixa saindo do último fechamento. A largura à direita da linha tracejada é fixa; o texto embaixo diz o prazo.

Embaixo, o acerto **daquele prazo**, com link para o placar: "Nesse prazo, acertamos 77 de 100 vezes". Sem `is_conclusive` (menos de 20 pregões distintos) no prazo: "Ainda há poucas faixas encerradas para dizer quanto acertamos", com o link "Ver o placar". Cripto não entra no placar e não mostra acerto.

A escolha de prazo (1 semana, 1 mês, 3 meses = 5, 21 e 63 sessões) muda a frase, os pontos, o acerto **e** o gráfico. Padrão: 1 mês, ou 7 dias em cripto.

Com `is_fallback = true`, o título vira **Faixa histórica**, a frase vira "Pelo histórico, daqui a 1 mês o preço costuma terminar entre…". O acerto e o link continuam, porque o placar também conta as faixas históricas e hoje todas são ([exemplo](mockups/v4/estado-faixa-historica-celular-claro.png)).

## 8. Telas

Arquivos em `mockups/v4/{nome}-{desktop|celular}-{claro|escuro}.png`; protótipo com o mesmo nome.

| Tela · rota | Mockup | Pergunta | Regras próprias |
|---|---|---|---|
| Início `/` | `inicio` | Como está meu dinheiro? | Seção 2. Comparação em três barras do ano corrente. Carteira com menos de 30 dias: o título é "Desde 02/12", não "Em 2026" |
| Início sem carteira | `inicio-sem-carteira` | Como começo? | Convite, três linhas do que a pessoa verá depois e o link "Olhar o mercado". `/carteira` sem carteira mostra a mesma tela |
| Descobrir `/descobrir` | `descobrir`, `descobrir-cripto` | O que existe no mercado? | Listas: Mais negociados, Maiores altas, Maiores baixas. Estado na URL: `mercado`, `tipo`, `lista`, `q`. 20 por vez. Altas e baixas só com ativos que negociaram mais de R$ 1 milhão no dia |
| Ativo `/ativo/{market}/{symbol}` | `ativo`, `ativo-cripto` | Quanto vale e o que pode acontecer? | "Na sua carteira" só aparece se a pessoa tem o ativo, com o link "Lançar compra ou venda" já com o ativo escolhido. Quem não tem vê no lugar só o link "Já tenho este ativo". FII: "por cota" no lugar de "por ação" |
| Ativo, com notícias (fase 9) | `ativo-noticias`, `ativo-sem-noticias` | O que saiu sobre ele? | Regras abaixo, em Notícias |
| Ativo, modo avançado | `ativo-avancado` | | Acrescenta velas, médias, IFR, indicadores e a previsão em números. A chave vale para todos os ativos e fica nas preferências. Nada do modo simples some |
| Carteira `/carteira?aba=` | `carteira`, `-desempenho`, `-proventos`, `-raio-x` | O que tenho e como vai? | Valor sempre no topo. Posições ordenadas por valor. "Adicionar" abre duas opções (`carteira-adicionar`): "Lançar compra ou venda" e "Atualizar pelo arquivo da B3". Menu no desktop, folha no celular. No celular, a frase "Resultado desde a compra, sem proventos" fica acima da lista |
| Importar `/carteira/importar` | `importar`, `importar-conferir`, `carteira-importada` | Como trago minha carteira? | Escolher já envia. Aceita vários arquivos de uma vez, de Movimentação e de Posição; o tipo é detectado e a prévia é uma só. Ativo não reconhecido não impede importar o resto e volta como próximo passo. No celular, "Escolha o arquivo", sem falar em soltar |
| Diferença `/carteira/conferir` | `importar-diferenca` | Por que não bate? | Título "Conferir carteira": o aviso logo abaixo diz o problema. Aparece quando o arquivo de Posição informa quantidade diferente da calculada. Uma diferença por vez. "Usar 200" cria um lançamento de ajuste pelo preço médio atual, marcado como ajuste. Desdobramento não lançado vem antes: mostra quantas unidades a pessoa tinha e quantas terá, com "Lançar o ajuste", "Importar da B3" e "Já está certo", que esconde o aviso só naquele aparelho |
| Lançar compra ou venda `/carteira/lancar?symbol=` | `cadastro-manual` | | Data começa em hoje. "Já tenho" pede quantidade e preço médio, sem data. A mesma tela edita e exclui lançamento |
| Ordens `/ordens?tipo=` | `ordens`, `ordens-simuladas` | O que está pendente? | Abas "Para a corretora" e "Simulação". Abre em "Para a corretora" se houver pendência; senão, na última usada |
| Nova ordem `/ordens/nova?market=&symbol=&side=&modo=simular\|preparar` | `ordem-nova`, `ordem-nova-preparar`, `ordem-nova-cripto` | Quanto custa e o que muda? | Um formulário para os dois modos; trocar o modo mantém os dados. O resumo se atualiza a cada mudança e é a confirmação. Abre com um lote (100 ações, 1 cota ou BDR) ou, na venda, com o que a pessoa tem; com valores ocultos, a posição não é preenchida. Compra em cripto abre em dólar. "Definir um limite" abre com o último preço e validade de 10 dias; se cair em fim de semana, a sexta antes. Na simulação, quem tem carteira vê também "Se fosse de verdade, ITUB4 iria de 19,8% para 27,0% da sua carteira" |
| Ordem `/ordens/{id}`; "Já executei" em `/ordens/{id}/executada` | `ordem-preparada`, `ordem-simulada`, `ordem-executada` | O que faço agora? | Copiar só em código, quantidade e preço. "Já executei" abre com a quantidade preparada, a data de hoje e o limite como preço, com o aviso "Este é o seu limite. Troque pelo preço da nota". Em ordem a preço do momento, o preço vem vazio |
| Placar `/placar` | `placar` | Dá para confiar? | Entrada pela Faixa provável. Sem `is_conclusive`: "34 faixas encerradas, ainda é pouco para uma conclusão", sem os 100 pontos. Nenhuma encerrada: explicar quando sai o primeiro resultado |
| Perfil `/perfil` | `perfil`, `perfil-apagar` | | Nome salva ao sair do campo; tema e chaves, na hora |
| Mudanças `/mudancas` (fase 6) | `mudancas`, `mudancas-vazia` | O que mudou para quem investe? | Regras abaixo |
| Mudança `/mudancas/{id}` (fase 6) | `mudanca` | Isso me afeta? O que faço? | Regras abaixo |
| Vendas e imposto `/carteira/imposto` (fase 6) | `vendas`, `vendas-acima`, `carteira-vendas` | Quanto vendi no mês? | Regras abaixo |
| Entrada | `login`, `login-erro`, `criar-conta`, `confirmar-email`, `senha-esqueci`, `senha-nova` | | Rotas atuais mantidas. No celular, login e cadastro abrem com a frase que explica o app. Sem vídeo. Nunca confirmar se um e-mail existe |

**Proventos.** Futuros antes dos recebidos. "Anunciado" e "Pago" sempre em texto. "Você vai receber" soma só os anunciados para os próximos 30 dias, já com o desconto estimado; cada linha traz "Ter até {data}". O valor grande é o líquido, com "R$ 35,50 antes do imposto" embaixo.

| Tipo | Regra | O que mostrar |
|---|---|---|
| JCP | 17,5% na fonte para pagamentos desde 01/01/2026; 15% antes disso. Vale a data do pagamento ou crédito | líquido + "antes do imposto" |
| Dividendo de empresa brasileira | sem retenção até R$ 50 mil no mês, da mesma empresa; acima disso, 10% sobre o total | valor cheio; se passar do limite, "antes do imposto" |
| Rendimento de FII | isento para pessoa física nas condições da lei (cotas em bolsa, ao menos 100 cotistas, menos de 10% das cotas) | valor cheio |
| BDR e qualquer outro | sem regra modelada | "antes do imposto" na linha **e** no total |

Conferido em 30/12/2026 no texto do Planalto: [LC 224/2025, arts. 8º e 14](https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp224.htm), [Lei 9.249/1995, art. 9º, § 2º](https://www.planalto.gov.br/ccivil_03/leis/l9249.htm), [Lei 15.270/2025](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15270.htm) e [Lei 11.033/2004, art. 3º](https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm). A LC 224 não prevê outra alíquota de JCP para 2027, e não achamos mudança aprovada; repetir a conferência em janeiro. Alíquota e data de início ficam em configuração do servidor, nunca na tela.

**Mudanças (fase 6).** Os textos dos mockups são rascunhos, ainda não aprovados.

*Lista*

- Com carteira: "Podem afetar sua carteira" e depois "Outras mudanças". Sem carteira, com erro na API ou enquanto ela acorda: uma lista só, sem os ativos. A tela nunca espera a API.
- Ordem: as que ainda vão valer, da mais próxima para a mais distante; depois as que já valem, da mais recente para a mais antiga. Sem filtro enquanto houver menos de 15.
- A linha mostra o título, "Pode afetar KNCR11 e HGLG11" e o selo "Vai valer em {data}" ou "Vale desde {data}". Mais de 3 ativos: "KNCR11, HGLG11 e mais 2". O resto fica no detalhe, para a lista ser lida de uma vez.

*Detalhe*, sempre nesta ordem: título, selo, "Pode afetar sua carteira", O que muda, Para quem, A partir de quando, O que fazer, Fonte oficial e "Conferido em {data}".

- "Pode afetar" lista os ativos com link e a nota do aviso, como "Não sabemos quais fundos têm esses títulos". Nunca dizer "afeta". Sem ativo relacionado, o bloco some; se o aviso tiver nota, ela vai para o fim de "Para quem".
- Aviso corrigido: "Corrigido em {data}: {o que mudou}", logo abaixo do selo. Volta a contar como novo.
- Fonte abre em outra aba. Endereço de aviso que não existe: "Não encontramos este aviso" e link para a lista.

**Vendas e imposto (fase 6).** Página própria, e não aba da Carteira: quatro abas já ocupam a largura do celular, e quem investe no longo prazo vende poucas vezes. Entradas:

- linha "Vendas e imposto" no fim da aba Posições (`carteira-vendas`), quando houver ao menos uma venda no histórico;
- aviso rápido depois de lançar uma venda: "Venda salva. Ver vendas do mês";
- próximo passo do Início, com prazo aberto.

Ordem da tela:

1. **Lembrete**, só com prazo aberto. "Novembro teve ganho acima do limite. Pela regra geral, o prazo de pagamento é 30/12." Em FII, ETF e BDR: "Novembro teve ganho com FIIs". Aparece em qualquer mês que a pessoa abrir. "Já resolvi" esconde naquele aparelho.
2. **Mês**, com setas. Abre no mês atual ou, com lembrete, no mês dele. Mês em andamento: "Você vendeu R$ 4.210,00 em ações até agora, em dezembro".
3. **Vendido contra o limite**, com a regra em duas frases e "Vendas feitas fora desta carteira também contam para o limite."
4. **Resultado do mês**, só com os grupos que tiveram venda. Se algo ficou fora, selo "Conta parcial".
5. **Ficou fora da conta**, com ativo, data, valor e motivo. Venda sem custo tem o link "Lançar a compra".
6. **Prejuízo a compensar**, separado em "Ações, ETFs e BDRs" e "FIIs", com a data do primeiro lançamento.
7. **Outros meses** do ano, só os que tiveram venda; toque troca o mês. Mês com mais de um grupo mostra um resultado por grupo, sem somar.
8. **Para calcular e pagar**, com o link do ReVar. Some se o lembrete já estiver na tela.

| Situação | O que muda |
|---|---|
| Sem carteira | o convite do Início |
| Nenhuma venda no mês | "Nenhuma venda em dezembro." sem barra; prejuízo e outros meses continuam |
| Nenhuma venda no histórico | "Você ainda não lançou nenhuma venda." |
| Acima do limite, com prejuízo | "Acima do limite", resultado negativo e o prejuízo somado ao acumulado; sem lembrete |
| Mais de uma carteira real | "Esta conta usa só esta carteira. O limite vale para a soma de todas." |
| Bonificação sem valor | "O ganho pode estar maior que o real: uma bonificação está sem valor." |
| Venda de ETF | "Se o ETF for de renda fixa, a regra é outra." |
| Ganho com ações dentro do limite e venda de ETF ou BDR no mesmo mês | duas linhas: "Ações" e "ETFs e BDRs". O ganho dentro do limite não gasta prejuízo |
| Vendeu só ETF, BDR ou FII | "Você vendeu R$ 3.166,00 em FIIs em julho", sem barra |
| Só venda de código não reconhecido | "Não reconhecemos o que você vendeu em julho", sem barra nem resultado |
| Resultado que não deu para calcular | "Não calculado", nunca R$ 0,00 |
| Mês fechado, em Prejuízo a compensar | "Saldo no fim de novembro." antes da data do primeiro lançamento |
| Venda fora da conta ou aviso em qualquer mês | "O saldo pode mudar: há venda fora da conta ou com aviso." |

As setas andam mês a mês e, na virada do ano, pulam para o ano mais próximo que teve venda. O mês fica no endereço (`?mes=2026-11`), sem valores.

Nunca mostrar valor a pagar, alíquota sobre o número da pessoa, "você deve", "ainda pode vender" ou quanto falta para o limite. "Ganho depois do prejuízo" leva sempre "Não é o valor do imposto".

**Notícias (fase 9).** Dois blocos na página do ativo. As manchetes e os jornais dos mockups são inventados.

*Por que mexeu?*

- Só aparece quando a última sessão teve variação forte, pela regra do plano da fase. Some no pregão seguinte.
- Abre com o fato: "PETR4 caiu 2,14% em 29/12. No mesmo dia, o Ibovespa subiu 0,58%." Em cripto, a comparação é com o Bitcoin; no próprio Bitcoin, sem comparação.
- Depois, até 3 textos do período, documentos oficiais primeiro, com a frase "Saíram perto dessa data. Isso não quer dizer que foram a causa."
- Sem texto: "Não encontramos notícia nem documento perto dessa data." O bloco continua, porque a comparação com o índice já ajuda.
- Nunca escrever "por causa de", "após" ou "puxada por".

*Notícias e documentos*

- 3 itens, do mais novo ao mais antigo; "Mostrar mais" abre de 10 em 10, na mesma página. Embaixo, "Atualizado hoje, 07:40", sem prometer horário.
- O que já está em "Por que mexeu?" não se repete; nesse caso, o título vira "Outras notícias e documentos". Se não sobrar nenhum, o bloco some.
- Link abre em outra aba, com `rel="noopener noreferrer"`. Manchete é texto puro, nunca `v-html`.
- Sem nenhuma: uma frase, sem painel vazio, com os nomes das fontes ligadas.
- 503 ou erro: os dois blocos somem. É conteúdo de apoio, e um aviso em todo ativo só atrapalharia. Exceção à regra da seção 9.

*Tom das notícias e Humor do mercado: futuro.* Desenho em [`futuro-tom`](mockups/v4/futuro-tom-desktop-claro.png). **Não implementar antes de o sentimento passar no teste** ([ADR-0013](../adr/0013-noticias-e-sentimento.md)). Até lá, nada aparece, nem "em breve".

| Situação | Frase |
|---|---|
| Negativas passam das positivas em 2 ou mais | Mais negativas que positivas |
| Positivas passam das negativas em 2 ou mais | Mais positivas que negativas |
| Diferença de até 1 | Tom dividido |
| Neutras são mais da metade (vale antes das outras) | Maioria neutra |
| Abaixo do mínimo | Dados insuficientes + "2 textos em 7 dias. Precisamos de pelo menos 5, de 3 fontes." |

- Sempre com contagens e base ("12 textos de 4 fontes, em 7 dias"). Sem nota de 0 a 100, ponteiro, rosto ou cor de alta e baixa.
- Com dados insuficientes, não mostrar as contagens por tom, e nunca pôr o humor do mercado no lugar.
- Não vira sinal, não entra na Faixa provável, não aparece no Início nem perto de Simular e Preparar ordem.

**Raio-X** abre com uma frase, sem julgamento: "Sua maior posição é ITUB4, com 1/5 da carteira. As 3 maiores somam 49%." Embaixo, a referência neutra: "Se os 7 ativos tivessem partes iguais, cada um teria 14,3%." Usar fração (1/2, 1/3, 1/4, 1/5, 1/10) só quando a diferença for de até 1 ponto; senão, porcentagem. Com até 3 ativos, omitir a segunda frase.

**Ordem vencida** guarda "Já executei" no histórico, sem prazo.

**Simulação em cripto** executa às 21h, quando começa o dia seguinte daquele mercado (00:00 UTC). Nunca falar em abertura às 10h.

**Carteira só com relatório de Posição:** no lugar do gráfico de desempenho, até haver 5 pregões: "O rendimento começa a ser contado em 30/12/2026. Para ver o passado, importe também a Movimentação."

**Lote e fracionário:** ações saem em lotes de 100, e o resto, de 1 a 99, vai pelo fracionário, com `F` no código. Só importa ao preparar; a simulação não mostra. Os botões − e + andam de 1 em 1.

| Quantidade | No resumo | Na ordem pronta |
|---|---|---|
| 100 | nada | um painel |
| 50 | "Vai pelo mercado fracionário. O código na corretora é ITUB4F." | um painel, já com `ITUB4F` |
| 150 | "Na corretora são duas ordens: 100 em ITUB4 e 50 em ITUB4F." | "1ª ordem" e "2ª ordem", cada uma com código e quantidade para copiar, e "Igual nas duas" com operação, tipo, preço e validade |

O mockup `ordem-preparada` mostra só o primeiro caso. "Já executei" pede a soma das duas e o preço médio.

**Simulado e real, em cada tela.** Uma tela mostra um dos dois, nunca os dois juntos:

| | Simulado | Real |
|---|---|---|
| Borda | tracejada (`ic-sim`), também nas listas | contínua (`ic-panel`) |
| Selo | "Simulado" no resumo, na ordem e na carteira simulada | nenhum |
| Título | "Simulação confirmada", "Simulação executada" | "Ordem pronta", "Ordem executada" |
| Botão | "Confirmar simulação", "Cancelar simulação" | "Preparar ordem", "Cancelar ordem" |
| Só aqui | saldo simulado | copiar dados e "Já executei" |
| Leitor de tela | cada linha da lista começa com "Simulação:" | |

**Ajustes da simulação:** "Ajustar saldo e custo" fica na carteira simulada, na aba Simulação. O saldo inicial some da edição depois da primeira ordem. Ações e Cripto têm contas separadas, trocadas por um seletor, e nunca são somadas.

**Confirmar sem resposta do servidor:** o formulário trava e o botão vira **Conferir**, que reenvia o mesmo pedido com a mesma chave. Se a ordem já existia, ela abre; senão, é criada uma vez. Lançar compra ou venda segue a mesma regra.

**Preferências que saem da tela:** telefone e avisos por e-mail ficam escondidos até existir envio (fase 9), sem apagar o que está salvo. "Velas de alta preenchidas" vai para o botão "Escolher", em Indicadores.

### Situação da ordem

| Estado na API | Texto | Ícone |
|---|---|---|
| `draft` | Rascunho | `pencil` |
| `confirmed`, `pending` | Aguardando + "Executa na abertura de 30/12, 10h" | `hourglass` |
| `handed_off` | Falta executar | `clipboard-list` |
| `filled` | Executada | `check` |
| `partially_filled` | Executada em parte + "30 de 50" | `check` |
| `cancelled` | Cancelada | `x` |
| `rejected` | Recusada + motivo | `x` |
| `expired` | Venceu + "Já executei", se preparada | `clock` |
| `unknown` | Conferindo com a corretora | `refresh-cw` |

## 9. Estados

Cada bloco carrega e falha sozinho. Uma falha em Proventos não derruba Posições.

| Estado | Quando | O que mostrar | Mockup |
|---|---|---|---|
| Carregando | até 5 s | esqueleto com o formato final; nada nos primeiros 300 ms | `estado-carregando` |
| Atualizando | troca de período ou filtro | manter o anterior a 60% de opacidade | |
| Abrindo com cópia | há cópia no aparelho e a API ainda não respondeu | a tela inteira com os últimos valores e "Valores de 28/12, vistos ontem às 09:12. Atualizando…". Troca sozinha, sem mover a tela | `estado-atualizando` |
| API acordando | sem cópia no aparelho e sem resposta há 5 s | "Ligando o servidor", barra de 0 a 60 s e contagem. Consultar `/health` a cada 3 s e abrir sozinho | `estado-acordando` |
| Erro | 75 s sem resposta, sem rede ou 5xx | o que falhou, que os dados estão salvos e "Tentar de novo" | `estado-erro` |
| Indisponível | 503 com `detail` em uma rota | "… ainda não estão disponíveis", só naquele bloco, sem repetir a tentativa nem falar do resto do app. Na página do ativo, "Na sua carteira", Proventos e Notícias somem | `estado-indisponivel` |
| Ordens indisponíveis | 503 nas ordens, em Nova ordem | "Ordens ainda não estão disponíveis" no topo, com o formulário travado e sem resumo | |
| Importação indisponível | 503 ao ler ou salvar o arquivo | "A importação ainda não está disponível. O problema não é o seu arquivo. Tente de novo mais tarde." | |
| Listas indisponíveis | 503 nas listas de Descobrir | "As listas ainda não estão prontas. Busque pelo nome ou código, ou abra um destes ativos." e 10 ativos do catálogo, sem preço. O filtro por tipo continua; "Mostrar" some | |
| Dado atrasado | falta o fechamento de uma sessão já coletável (depois das 9h do dia seguinte) | linha de data com alerta e "no pregão de 23/12" no lugar de "no último pregão" | `estado-atrasado` |
| Vazio | sem ordens, sem resultado | o que é, por que está vazio, uma ação | `estado-vazio-ordens`, `estado-busca-vazia` |
| Arquivo recusado | formato, tamanho ou conteúdo | motivo exato e "Escolher outro arquivo" | `estado-arquivo-recusado` |
| Sem mudança publicada | nenhum aviso aprovado | menu e Perfil sem o item; no endereço, "Nenhuma mudança publicada" | `mudancas-vazia` |
| Conta parcial | alguma venda ficou fora | selo no resultado e a lista do que faltou | `vendas-acima` |
| Sem notícias | nenhuma ligada ao ativo em 90 dias | frase única com as fontes; "Por que mexeu?" fica, se houver variação forte | `ativo-sem-noticias` |
| Sem previsão | 404, faixa ainda não calculada ou ativo fora do universo | o bloco Faixa provável dá lugar a "A faixa deste ativo ainda não foi calculada." Sinais sem itens somem | |
| Sem proventos | lista de proventos vazia | "Ainda não temos proventos deste ativo." Só dizer "Não pagou proventos nos últimos 12 meses" quando há provento mais antigo na lista | |
| Sessão vencida | 401 após renovar | volta ao login com aviso e retorna à mesma página depois | |
| Página inexistente | rota ou ativo | "Não encontramos esta página" + busca | |

**Cópia no aparelho.** Vale para Início e Carteira:

- Guarda a última resposta boa dessas telas, com data dos preços e hora em que foi vista. Nada de CPF, conta, token ou arquivo importado.
- É separada por pessoa (`sub`). Só abre com sessão ativa da mesma pessoa.
- Apagada ao sair, ao apagar a conta, quando a sessão vence e quando entra outra pessoa. Vence em 30 dias.
- Com "Ocultar valores" ligado, a tela já abre oculta; os números nunca aparecem por um instante.
- Falhou depois de 75 s: a cópia continua, e a linha vira "Não conseguimos atualizar. Tentar de novo".
- Botão que grava ("Já executei", "Importar") mostra "Enviando…" até a API responder. Nada é gravado só no aparelho.

A API pode estar acordando **e** a pessoa no login: a entrada usa o Supabase e não espera. O aviso só aparece depois, na tela que precisa da API.

Avisos rápidos (toast) só confirmam o que já terminou, com "Desfazer" quando existir. Somem em 6 s e pausam com ponteiro ou foco. Erro nunca vai em toast.

## 10. Textos

Português do Brasil, frase curta, "você". Botão começa com verbo e diz o resultado. Título em frase comum, sem caixa alta. Sem travessão, exclamação ou "ops".

| Termo técnico | Na tela | Ajuda (`?`) |
|---|---|---|
| Volatilidade | Oscilação: baixa, média, alta, muito alta | "Quanto o preço costuma variar. Baixa: menos de 25% ao ano. Média: até 40%. Alta: até 60%." |
| Intervalo de previsão | Faixa provável | "Onde o preço deve estar no fim do prazo, em 8 de cada 10 casos, segundo nosso modelo." |
| Data-com | Para receber, ter até | "Quem tem o ativo no fim deste dia recebe o provento. É a data-com." |
| Força relativa | Mais forte (ou mais fraco) que o Ibovespa | "Compara a variação dos dois no mesmo período." |
| Drawdown | Maior queda | "Do ponto mais alto ao mais baixo no período." |
| Beta | Se o Ibovespa cair 10% | "Estimativa pelos últimos 12 meses. Pode ser diferente na próxima queda." |
| Ordem a mercado / limitada | Preço do momento / Definir um limite | |
| Benchmark | o nome: CDI, Ibovespa | "CDI é a referência da renda fixa." |
| JCP | JCP | "Juros sobre capital próprio: outra forma de a empresa dividir o lucro. Tem imposto de 17,5%, já descontado antes de cair na sua conta." |
| Prejuízo a compensar | Prejuízo a compensar | "Perda de vendas passadas que pode abater ganho futuro do mesmo grupo. Precisa ter sido informada na declaração." |
| Day trade | possível day trade | "Compra e venda do mesmo ativo no mesmo dia. Tem regra própria, que o app não calcula." |
| DARF | guia de pagamento (DARF) | "Documento usado para pagar imposto federal." |
| Fato relevante | Fato relevante | "Aviso oficial que a empresa é obrigada a publicar quando algo pode afetar o preço." |
| Sentimento (futuro) | Tom das notícias; Humor do mercado | "Conta se as manchetes são boas, ruins ou neutras. Não mede o que os investidores pensam." |
| Provento | Proventos | "Dinheiro que o ativo paga: dividendo, JCP ou rendimento de FII." |

| Situação | Texto |
|---|---|
| Data em dia | Preços do fechamento de ontem, 29/12 |
| Data, depois de fim de semana | Preços do fechamento de sexta, 08/01 |
| Abrindo com cópia | Valores de 28/12, vistos ontem às 09:12. Atualizando… |
| Provento sem imposto calculado | R$ 18,40 antes do imposto |
| Diferença com a B3 | ITUB4: calculamos 180, a B3 informa 200. Pode faltar uma compra antiga, uma bonificação ou uma transferência entre corretoras. |
| Execução parecida com a da B3 | É o mesmo negócio de 29/12? Você já importou da B3 uma compra igual de WEGE3. Se for o mesmo, ele não entra de novo. Sim, é o mesmo · Foi outro negócio |
| Linha da importação parecida com ordem executada | Parece a ordem que você executou em 28/12. Corrigir a data dela |
| Ativo não reconhecido | Não reconhecemos o código ELET3. Se deixar para depois, importamos o resto e perguntamos de novo no Início. |
| Desdobramento não lançado | MGLU3 teve um desdobramento em 10/12 que não está na sua carteira. O valor pode estar errado até você importar o arquivo da B3 de novo ou lançar o ajuste. |
| Data atrasada | Preços parados em 23/12, 2 pregões atrás. O valor pode ter mudado. |
| Cripto | Atualizado hoje, 09:00 |
| Previsão | É um cenário, não uma promessa. |
| Login inválido | E-mail ou senha inválidos. Confira os dois e tente de novo. |
| Sessão vencida | Sua sessão terminou. Entre de novo para voltar aonde estava. |
| Cadastro | Se este e-mail for novo, enviamos um link para {e-mail}. Ele vale por 24 horas. |
| Senha esquecida | Se existir uma conta com este e-mail, o link chega em instantes. |
| Link vencido | Este link não vale mais. Peça um novo. |
| Senha trocada | Senha atualizada. |
| Arquivo não é Excel | Este arquivo não é da B3. "{nome}" não é Excel. Baixe o arquivo .xlsx de Movimentação e tente de novo. |
| Excel de outro formato | Não reconhecemos as colunas de "{nome}". Baixe de novo em Extratos, Movimentação. |
| Arquivo grande | "{nome}" passa de 5 MB. Baixe períodos menores e envie todos juntos. |
| Nada novo no arquivo | Tudo deste arquivo já está na sua carteira. |
| Importação pronta | Carteira atualizada. 34 lançamentos importados. |
| Saldo simulado insuficiente | Faltam R$ 1.204,00 de saldo simulado. Diminua a quantidade. |
| Venda maior que a posição | Você tem 200 ITUB4. Informe até 200. |
| Falha ao confirmar ordem | Não sabemos se a ordem foi salva. Toque em Conferir. Se ela já estiver salva, abrimos a mesma, sem criar outra. |
| Falha ao salvar lançamento | Não sabemos se foi salvo. Toque em Conferir. Se já estiver salvo, não lançamos de novo. |
| Regra do limite | Regra geral: até R$ 20 mil vendidos em ações no mês, o ganho com ações é isento. Conta o total vendido, não o lucro. ETFs, BDRs e FIIs não têm essa isenção. |
| Ferramenta oficial | O Investclaro não calcula o imposto. O ReVar, da Receita, é gratuito, faz a conta e emite a guia de pagamento (DARF). |
| Venda sem custo | Não sabemos o preço de compra. Lançar a compra |
| Venda maior que o histórico | Você vendeu mais do que as compras que conhecemos. Importar um período maior |
| Venda de unit | É uma unit, que reúne mais de uma ação. Não achamos regra oficial que diga se ela conta para o limite. |
| Venda de código não reconhecido | Não reconhecemos este código, então a venda não entrou em nenhum total. Dizer qual é o código |
| Embaixo de "Ficou fora da conta" | Estão no total vendido, mas não no resultado. Com código não reconhecido na lista: "As outras estão…"; só ele: sem a frase |
| Próximo passo, vendas com prazo | Pela regra geral, o prazo de pagamento é 30/12. O cálculo do imposto é feito no ReVar, da Receita. |
| Nenhuma mudança | Nenhuma mudança publicada. Quando uma regra ou imposto mudar para quem investe, o aviso aparece aqui, com a fonte oficial. |
| Sem notícia | Nenhuma notícia encontrada nas fontes que acompanhamos: B3, InfoMoney, Valor e Agência Brasil. |
| Variação forte sem texto | Não encontramos notícia nem documento perto dessa data. |
| Variação forte com texto | Saíram perto dessa data. Isso não quer dizer que foram a causa. |
| Link de notícia, para leitor de tela | {manchete}, {fonte}, {data}, abre em outra aba |
| Sinal de preço fora da faixa | O preço passou da faixa provável. Previmos até R$ 39,80 em 1 semana; fechou em R$ 40,15. |

Horários de Brasília, sem escrever o fuso. Datas `29/12`; com ano quando não for o corrente. "Hoje" e "ontem" sempre com a data.

## 11. Tarefas e passos

Passo é cada toque ou envio, a partir do Início, com a pessoa já dentro do app.

| Tarefa | Caminho | Passos |
|---|---|---:|
| Saber como está a carteira | abrir | 0 |
| Trazer a carteira, com o arquivo pronto | Importar da B3 → escolher arquivo → Importar 34 | 3 |
| Atualizar pelo arquivo | Carteira → Adicionar → Atualizar pelo arquivo → escolher → Importar | 5 |
| Lançar uma compra à mão, primeira vez | Lançar à mão → ativo, quantidade, preço → Salvar | 5 |
| Lançar uma compra, com carteira | Carteira → Adicionar → Lançar → ativo, quantidade, preço → Salvar | 7 |
| Lançar uma compra de ativo que já tem | Carteira → ativo → Lançar compra ou venda → quantidade, preço → Salvar | 6 |
| Corrigir uma diferença com a B3 | Conferir → Usar 200 | 2 |
| Ver a faixa provável de um ativo | buscar → escolher | 2 |
| Simular uma compra | buscar → escolher → Simular → quantidade → Confirmar simulação | 5 |
| Preparar uma ordem | buscar → escolher → Preparar ordem → quantidade → limite → Preparar ordem | 6 |
| Dizer que executou | Já executei → conferir o preço → Atualizar carteira | 3 |
| Ver quanto vai receber | abrir | 0 |
| Ver o que saiu quando um ativo da carteira caiu | linha em "O que mudou" | 1 |
| Abrir a notícia | linha em "O que mudou" → manchete | 2 |
| Entender uma regra nova que pode afetar a carteira | linha em "O que mudou" | 1 |
| Ver todas as mudanças | barra lateral; no celular, Perfil → Mudanças nas regras | 1 a 2 |
| Ver quanto vendeu no mês | Carteira → Vendas e imposto | 2 |
| Comparar com CDI e Ibovespa | abrir; detalhe em Ver desempenho | 0 a 1 |
| Ver se a previsão acerta | na página do ativo, link da faixa | 1 |
| Trocar o tema | botão na barra lateral; no celular, Perfil → opção | 1 a 2 |

A parte lenta da importação é na B3: entrar, abrir Extratos, filtrar e baixar. Por isso as instruções ficam na mesma tela do envio. O caminho dos menus veio de um guia da própria B3 e **precisa ser conferido** com o site atual antes de publicar.

## 12. Acessibilidade

Alvo: WCAG 2.2 AA.

### Contraste medido

| Texto ou elemento / fundo | Claro | Escuro | Mínimo |
|---|---:|---:|---:|
| `text` / `bg` | 13,09 | 15,16 | 4,5 |
| `text` / `surface` | 13,77 | 13,63 | 4,5 |
| `text` / `surface-2` | 12,21 | 11,84 | 4,5 |
| `text` / `bg-nav` | 11,99 | 16,01 | 4,5 |
| `text` / `selected` | 11,47 | 10,17 | 4,5 |
| `text-2` / `bg` | 6,37 | 9,60 | 4,5 |
| `text-2` / `surface` | 6,71 | 8,63 | 4,5 |
| `text-2` / `surface-2` | 5,95 | 7,50 | 4,5 |
| `text-2` / `bg-nav` | 5,84 | 10,14 | 4,5 |
| `text-2` / `notice-bg` | 6,03 | 8,03 | 4,5 |
| `text-3` / `bg` | 4,83 | 7,22 | 4,5 |
| `text-3` / `surface` | 5,09 | 6,49 | 4,5 |
| `text-3` / `surface-2` | 4,51 | 5,64 | 4,5 |
| `link` / `bg` | 6,72 | 9,19 | 4,5 |
| `link` / `surface` | 7,07 | 8,26 | 4,5 |
| `link` / `surface-2` | 6,27 | 7,18 | 4,5 |
| `link` / `notice-bg` | 6,36 | 7,69 | 4,5 |
| `on-primary` / `primary` | 11,04 | 7,93 | 4,5 |
| `on-primary` / `primary-hover` | 7,87 | 9,39 | 4,5 |
| `notice-text` / `notice-bg` | 7,41 | 9,90 | 4,5 |
| `up` / `bg` | 5,38 | 8,33 | 4,5 |
| `up` / `surface` | 5,66 | 7,49 | 4,5 |
| `up` / `surface-2` | 5,02 | 6,51 | 4,5 |
| `down` / `bg` | 5,61 | 7,92 | 4,5 |
| `down` / `surface` | 5,90 | 7,12 | 4,5 |
| `down` / `surface-2` | 5,23 | 6,18 | 4,5 |
| `down` / `down-bg` | 5,07 | 6,94 | 4,5 |
| `border-strong` / `bg` | 3,25 | 4,71 | 3 |
| `border-strong` / `surface` | 3,42 | 4,23 | 3 |
| `border-strong` / `surface-2` | 3,04 | 3,68 | 3 |
| `focus` / `bg` | 6,72 | 9,70 | 3 |
| `focus` / `surface` | 7,07 | 8,72 | 3 |
| `c1` / `surface` | 3,54 | 5,82 | 3 |
| `c2` / `surface` | 3,47 | 5,44 | 3 |
| `c3` / `surface` | 7,62 | 3,40 | 3 |
| `c4` / `surface` | 5,50 | 3,33 | 3 |
| `c1` / `bg` | 3,36 | 6,47 | 3 |
| `c2` / `bg` | 3,30 | 6,05 | 3 |
| `c3` / `bg` | 7,24 | 3,79 | 3 |
| `line` / `surface` | 11,62 | 13,63 | 3 |

Também medidos: texto no convite petróleo, 8,0:1; botão âmbar sobre ele, 6,6:1. `border` fica abaixo de 3:1 de propósito: é divisória, nunca o único limite de um controle.

### Verificação dos protótipos (30/12/2026)

- **axe-core**, regras A e AA: 57 páginas, dois temas, 1440 e 360 px. Nenhuma falha em 228 execuções, 32 delas nas telas da fase 6.
- **Teclado:** todo controle recebe foco visível, percorrido com Tab nas 57 páginas.
- **Largura:** sem rolagem horizontal da página em 320, 360, 820 e 1440 px.
- **Não testado:** leitor de tela, zoom de 200% e pessoas reais. O protótipo não implementa setas, `Esc` nem retorno de foco; isso se testa no app.

### Teclado

| Onde | Regra |
|---|---|
| Página | "Ir para o conteúdo" é o primeiro Tab. Ao trocar de rota, o foco vai para o `h1` |
| `/` | foca a busca, exceto dentro de campo |
| Busca e escolha de ativo | ↓ ↑ andam, Enter abre, Esc fecha e mantém o texto |
| Opções (período, prazo, modo) | um Tab entra no grupo; ← → trocam |
| Abas da Carteira | links comuns: Tab e Enter |
| Gráfico | recebe foco; ← → andam por sessão, Home e End vão às pontas; o balão é lido por `aria-live` |
| Ajuda e menus | Enter abre, Esc fecha e devolve o foco |
| Quantidade | ↑ ↓ somam e tiram 1 |
| Envio com erro | foco no primeiro campo errado; a mensagem é ligada por `aria-describedby` |
| Apagar conta | botão só liga com "APAGAR" digitado; Enter no campo não envia |

### Outros

- Alvo de toque de 44 × 44 px. A ajuda `?` tem 28 px visíveis e 44 de área.
- Seta e sinal: `▲` é `aria-hidden`; o texto lido é "alta de 1,12%" ou "queda de 2,14%".
- Valores ocultos são lidos como "valor oculto".
- `role="status"` para carregando e importado; `role="alert"` só para erro.
- `lang="pt-BR"`; códigos de ativo com `translate="no"`. Campo de senha aceita colar e gerenciador.

## 13. Dados por tela

### Mapa

Prefixo `/api/v1`. **Negrito** é rota que nenhum plano prevê.

| Tela · rota do site | Rotas da API |
|---|---|
| Todas | `/health`, `/freshness`, `/preferences` |
| Início `/` | `/portfolios`, `/portfolios/{id}/summary`, `/income`, `/orders?state=`, **`/portfolios/{id}/signals`**. Fase 9: **`/portfolios/{id}/news-highlights`** |
| Descobrir `/descobrir` | `/assets?q=`, `/assets/lists` |
| Ativo `/ativo/{market}/{symbol}` | `/assets/{m}/{s}`, `/bars`, `/events`, `/forecast`, `/signals`, `/forecasts/scorecard`; posição em `/summary`. Fase 9: `/news`, `/moves` |
| Ativo, modo avançado | as acima e **`/assets/{m}/{s}/indicators`** |
| Carteira `/carteira?aba=` | `/portfolios/{id}/summary`, `/performance`, `/income`, `/risk` |
| Importar `/carteira/importar` | `/portfolios/{id}/imports/preview`, `/imports`, **`DELETE …/imports/{batch}`** |
| Diferença `/carteira/conferir` | **`/portfolios/{id}/differences`** |
| Lançar `/carteira/lancar` | `/portfolios/{id}/transactions` |
| Nova ordem `/ordens/nova` | **`POST /orders/preview`**, `POST /orders` |
| Ordens `/ordens`, `/ordens/{id}` | `/orders`, `/orders/{id}`, **`POST /orders/{id}/executed`** |
| Placar `/placar` | `/forecasts/scorecard` |
| Perfil `/perfil` | `/preferences`, `/account/export`, `DELETE /account` |
| Mudanças `/mudancas`, `/mudancas/{id}` | nenhuma: arquivos do site; `/portfolios/{id}/summary` só para "pode afetar" |
| Vendas e imposto `/carteira/imposto` | `/portfolios/{id}/sales-tax?year=` |
| Entrada | Supabase Auth |

### Lista final por fase

O que cada back-end precisa entregar **além** do que o plano da fase já descreve. Nomes são sugestão; o conteúdo é o que importa. Valores em dinheiro saem como `numeric`, porcentagens em pontos (`11.8`), datas de pregão sem hora.

#### Fase 1, segunda entrega (proventos)

| Rota | Campos |
|---|---|
| `/assets/{m}/{s}/events` | `kind` (`dividend`, `jcp`, `fii_income`, `other`), `status` (`announced`, `paid`), `gross_per_unit`, `net_per_unit`, `tax_status`, `record_date` (data-com), `payment_date` |
| idem, resumo | `gross_per_unit_12m`, `yield_12m_pct` |

`tax_status`: `exempt`, `estimated` ou `unknown`. Com `unknown`, `net_per_unit` é nulo e a tela escreve "antes do imposto". Regras e fontes na seção 8. A alíquota é escolhida pela data de pagamento.

#### Fase 2

| Rota | Campos |
|---|---|
| `/preferences` | `theme`, `default_market`, `advanced_mode` (já no plano) |
| `/freshness`, para a B3 | `last_session`, `expected_session`, `sessions_behind` |
| `/assets/lists?market=&list=&class=&limit=&offset=` | `list`: `most_traded`, `gainers`, `losers`. Linha: `symbol`, `name`, `asset_class`, `close`, `change_pct`, `financial_volume`, `volatility_level` (`low`, `medium`, `high`, `very_high`), `trade_date`. Mais `total`. Altas e baixas só com volume acima de R$ 1 milhão |
| `/assets?q=` | aceitar busca sem `market`, nos dois mercados |
| `/assets/{m}/{s}` | `change_pct`, `volatility_level`. Hoje só há `last_bar` |
| `/assets/{m}/{s}/indicators` | médias 20, 50 e 200, IFR 14, MACD, volatilidade anual, beta, maior queda em 12 meses, volume contra a média. `/features` só cobre cripto. Enquanto não existir, o modo avançado mostra velas e previsão em números |

A cópia no aparelho é só do site e não pede rota.

#### Fase 3

| Rota | Campos |
|---|---|
| `/portfolios/{id}/summary` | `total`, `day_change`, `day_change_pct`, `session_date`, `invested`, `last_transaction_date`, `open_issues` (`unrecognized`, `differences`) |
| idem, por posição | `symbol`, `name`, `asset_class`, `quantity`, `average_price`, `price`, `value`, `weight_pct`, `day_change_pct`, `day_contribution`, `result_pct` |
| idem, ano corrente | `return_pct`, `cdi_pct`, `ibov_pct`, `start_date` |
| `/portfolios/{id}/performance?period=` | séries de carteira, CDI e IBOV em % acumulada desde a mesma data; `invested`, `market_value`, `income_received`, `total_result` |
| `/portfolios/{id}/income` | futuros e recebidos com `symbol`, `kind`, `status`, `quantity`, `gross_amount`, `net_amount`, `tax_status`, `record_date`, `payment_date`; `upcoming_30d` e total por mês, com `has_unknown_tax` |
| `/portfolios/{id}/risk` | `top_position`, `top3_weight_pct`, `positions_count`, `equal_weight_pct`, `sector_weights`, `daily_move_pct`, `daily_move_amount`, `max_drawdown_pct` com início, fim e `to_recover_pct`, `drop_if_ibov_minus_10_pct` |
| `POST …/imports/preview` | vários arquivos em uma chamada. Por arquivo: `file_name`, `report_type`, `error`. No conjunto: contagens `new`, `existing`, `unrecognized`, linhas; por não reconhecido, `source_symbol`, `quantity`, `first_date`, `suggested_symbol` |
| `POST …/imports` | aceita `resolutions[]` (`source_symbol`, `symbol` ou `later`). Itens `later` ficam guardados e aparecem em `open_issues` |
| `DELETE …/imports/{batch}` | desfaz a importação |
| `/portfolios/{id}/differences` | `symbol`, `computed_quantity`, `reported_quantity`, `reported_date`. `POST …/differences/{symbol}/adjust` cria o ajuste pelo preço médio atual |
| `/portfolios/{id}/transactions` | tipos `buy`, `sell`, `initial_position` (quantidade e preço médio, sem data) e `adjustment` |
| `/account` | contagem de ativos e ordens, para a tela de apagar |

A confirmar com o arquivo real: se o valor de JCP na Movimentação já vem líquido. Se vier, não descontar de novo.

#### Fase 4

| Rota | Campos |
|---|---|
| `/assets/{m}/{s}/forecast` | por prazo: `horizon_sessions`, `lower`, `median`, `upper`, `volatility`. No conjunto: `reference_price`, `reference_date`, `target_date`, `is_fallback`, `model_version` |
| `/assets/{m}/{s}/signals` | `kind`, `values` usados na frase, `date`, `horizon_sessions` |
| `/portfolios/{id}/signals` | os mesmos campos, só dos ativos da carteira, em uma chamada; `is_new` desde o último pregão. Depende da fase 3 |
| `/forecasts/scorecard?market=` | `hits`, `total`, `from`, `to`; o mesmo **por prazo**, usado também na página do ativo; últimas encerradas com `symbol`, `lower`, `upper`, `final_price`, `horizon_sessions`, `hit` |

#### Fase 5

| Rota | Campos |
|---|---|
| `POST /orders/preview` | `reference_price`, `reference_date`, `estimated_costs`, `total`, `executes_at`, `broker_symbol`, `lot_kind`, `weight_before_pct`, `weight_after_pct`. Na simulação, também `balance_after`; os pesos são os da carteira **real**, nulos se não houver |
| `POST /orders/{id}/executed` | recebe `quantity`, `price`, `date` e cria o lançamento. Vale para `handed_off` **e** para `expired` de ordem preparada |
| `POST /orders/{id}/not_executed` | encerra a pergunta. Em `expired`, registra que já foi perguntado |
| `/orders` | filtros `state` e `executor`; `reject_reason`, `needs_answer` |
| Carteira simulada | `free_balance`, `invested_value`, `result_pct`, `start_date`. Cripto com saldo próprio em dólar |
| Cripto | aceitar só `executor` simulado; `executes_at` na próxima virada do dia UTC |

**Fases 3 e 5, compra repetida:** uma ordem marcada como executada cria um lançamento, e o próximo arquivo da B3 traz a mesma compra com outra impressão digital. A prévia precisa casar por ativo, data, operação e quantidade e contar como `existing`.

#### Fase 6

O plano já traz o formato do aviso e quase todos os campos de `/sales-tax`. Falta:

| Onde | Campos |
|---|---|
| Aviso (JSON) | nada a acrescentar. A tela usa `title`, `effective_date`, `published_on`, `checked_on`, `affects`, `correction`, `sources` e os quatro textos |
| `/portfolios/{id}/sales-tax?year=` | por mês, `sales_count` e `calculated_count` em cada grupo ("6 vendas, 4 na conta"); na raiz, `reminder` com `month`, `deadline` e `groups`, também quando o prazo cai em outro ano (dezembro vence em janeiro); `years_with_sales`, para as setas |
| `/portfolios/{id}/summary` | em `open_issues`, `sales_deadline` (`month`, `deadline`), para o Início não chamar `/sales-tax`; `has_sales`, para a linha em Posições |

Aviso aberto e "Já resolvi" ficam só no aparelho, separados por pessoa, e somem ao sair, como a cópia da seção 9.

**A decidir no plano:** se day trade entra na soma dos R$ 20 mil. O mockup soma, porque o total pode ficar maior que o da regra, mas nunca menor.

#### Fase 9

| Rota | Campos |
|---|---|
| `/assets/{m}/{s}/news?limit=&before=` | `id`, `kind` (`news`, `filing`), `filing_type` (`material_fact`, `notice`, `other`), `title`, `source_name` (nome para exibir), `url`, `published_at` e `time_known` (falso: a fonte só informa o dia; mostrar a data sem hora); no conjunto, `updated_at` (última coleta concluída), `sources` (nomes das fontes ligadas) e `next_before`, nulo no fim |
| `/assets/{m}/{s}/moves?limit=1` | `session_date`, `return_pct`, `benchmark` (`IBOV`, `BTC` ou nulo), `benchmark_return_pct`, `is_latest_session`, `items[]` com os campos de `news`, documentos primeiro |
| **`/portfolios/{id}/news-highlights`** | só dos ativos da carteira, em uma chamada: `moves[]` com `symbol`, `session_date` e `items_count`; `material_facts[]` com `symbol`, `published_at`, `time_known` e `news_id`, publicados desde o fechamento anterior ao último pregão com preço |
| `/assets/{m}/{s}/sentiment` e `/markets/{m}/sentiment` (entrega 4, futuro) | `status`, `positive`, `negative`, `neutral`, `texts`, `sources_count`, `window_hours`, `min_texts`, `min_sources`, `model_version`. A frase é montada no site |

O site tira de `/news` o que já veio em `/moves`, comparando `id`.

**Janela do "Por que mexeu?", decidida em 30/12/2026:** vai do fechamento anterior ao fechamento da sessão. O que sai depois conta para a sessão seguinte.

## 14. Pesquisa

Fontes consultadas em 30/12/2026. "Resumo" indica que só o resumo da busca foi lido, sem acesso à página.

| O que orientou | Fonte |
|---|---|
| Esconder a navegação reduz quase à metade a chance de ela ser achada; por isso, barras sempre visíveis | [NN/g, 179 participantes](https://www.nngroup.com/articles/hamburger-menus/) (resumo) |
| Botões de período pequenos atrapalharam 4 de 7 pessoas; saldo sempre exposto incomodou. Daí os 44 px e o olho | [Estudo de caso do Robinhood](https://uxdesign.cc/4-ways-to-improve-robinhood-ux-case-study-38c21774238e) (resumo; amostra pequena) |
| Quem começa tem mais problemas no início; "por onde começar" na tela inicial ajudou | [Markswebb](https://markswebb.com/projects/investment-apps-ux/) (resumo) |
| Confete, cores fortes e lista de "populares" estimulam negociar por impulso | [NBC News](https://www.nbcnews.com/tech/tech-news/confetti-push-notifications-stock-app-robinhood-nudges-investors-toward-risk-n1053071) |
| Mostrar incerteza como contagem de pontos melhora a estimativa e a decisão | [Kay, 2016](https://idl.uw.edu/papers/when-ish-is-my-bus) e [Fernandes, 2018](https://idl.uw.edu/papers/uncertainty-bus) (resumo) |
| Profissionais leram mal faixas de previsão, mesmo com explicação curta. Por isso a frase vem antes do desenho | [arXiv 2610.18679](https://arxiv.org/pdf/2610.18679) (resumo) |
| Lançamento manual e integração são as entradas usuais; a integração da B3 é paga e pode levar 3 dias úteis | [Investidor10](https://investidor10.com.br/conteudo/gerenciador-de-carteira-de-investimentos-investidor10-como-funciona-e-quais-recursos-oferece-121429/) |
| Valor errado e dado atrasado estão entre as queixas do Kinvo e do TradeMap; por isso data sempre visível e diferença mostrada | [Reclame Aqui, Kinvo](https://www.reclameaqui.com.br/empresa/kinvo/lista-reclamacoes/) e [TradeMap](https://www.reclameaqui.com.br/trademap/trademap-falha-na-integracao-com-b3-e-constantes-desconexoes-de-conta-sem-retorno-do-suporte_kFK5-K75NFcCbhFo/) (resumo; relatos individuais) |
| Caminho Extratos, Movimentação, Filtrar, baixar em Excel | [Guia da B3, 2022](https://b3.com.br/data/files/15/64/1A/AD/CDD8F710C3D7B7F7AC094EA8/Material_IR22_Area_logada_v4.pdf) |

Não achamos descrição confiável da tela inicial do Wealthfront. Os dez pontos são adaptação nossa: nenhum estudo testou exatamente este formato. Vale confirmar com pessoas.

## 15. Pronto quando

- As telas batem com os mockups nos dois temas, em 1440 e 360 px.
- Só tokens: nenhuma cor escrita direto em componente.
- Todos os estados da seção 9 existem na tela.
- axe sem falhas A e AA; tarefas da seção 11 feitas só com teclado.
- Nenhum termo técnico sem ajuda fora do modo avançado; nenhum texto recomenda operação.
- Simulado e real nunca somam no mesmo total.
- Três pessoas que não conhecem o app dizem, em poucos segundos, o que o Início mostra.

## 16. Ideias para depois

Registradas da avaliação de 30/12/2026, sem desenho e fora das fases atuais:

- Aviso de concentração em "O que mudou".
- Mostrar quando um ETF repete ações que a pessoa já tem.
- Definir ou reiniciar o saldo fictício.
- Segundo caminho para o Placar, no fim de Descobrir.
- Busca que tolera erro de grafia.
- Tela final depois de apagar a conta.
