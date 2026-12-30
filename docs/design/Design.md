# Investclaro: design v4

30/12/2026 · Substitui a [v3](archive/2026-08-23-design-v3.md). É a **única fonte de regras de interface**.

- Valores visuais: [`prototypes/v4/tokens.css`](prototypes/v4/tokens.css). Este documento explica o uso.
- Telas: [`mockups/v4/`](mockups/v4/) (imagens) e [`prototypes/v4/`](prototypes/v4/) (HTML navegável; abra `inicio.html`).
- Se imagem e texto divergirem, vale o texto. Os números das telas são **exemplos**.
- A faixa "Protótipo com dados de exemplo" não faz parte do app.

Sumário: [1 Princípios](#1-princípios) · [2 Início e próximo passo](#2-início-e-próximo-passo) · [3 Navegação](#3-navegação) · [4 Tokens](#4-tokens) · [5 Layout](#5-layout) · [6 Componentes](#6-componentes) · [7 Gráficos](#7-gráficos) · [8 Telas](#8-telas) · [9 Estados](#9-estados) · [10 Textos](#10-textos) · [11 Tarefas e passos](#11-tarefas-e-passos) · [12 Acessibilidade](#12-acessibilidade) · [13 Dados por tela](#13-dados-por-tela) · [14 Pesquisa](#14-pesquisa) · [15 Pronto quando](#15-pronto-quando)

## 1. Princípios

1. **Resposta antes do gráfico.** Toda tela abre com uma frase ou um número que responde à pergunta dela. No Início não há gráfico de linha.
2. **Uma próxima ação.** A tela mostra só o passo que faz sentido agora (seção 2). Sem pendência, o bloco some.
3. **Menos telas, menos passos.** Simular e preparar usam o mesmo formulário. A importação tem uma única tela de conferência.
4. **Linguagem comum.** Termo técnico só no modo avançado, ou com ajuda (`?`) ao lado.
5. **Todo número diz de quando é** e contra o que se compara.
6. **Alta e baixa têm sinal, seta e cor.** Nunca só a cor.
7. **Simulado não se confunde com real**: borda tracejada e selo "Simulado".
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
| 1 | Sem carteira | Convite ocupa o topo da tela | Importar da B3 · Cadastrar à mão |
| 2 | Ordem preparada sem resposta | Você já executou esta ordem? | Já executei · Ver ordem |
| 3 | Importação com item não reconhecido | Um ativo precisa de você | Resolver |
| 4 | Último lançamento importado há mais de 45 dias e nenhuma ordem executada depois | Sua carteira mudou desde novembro? | Atualizar carteira · Não mudou |

"Não mudou" esconde o passo 4 por 45 dias. Dado atrasado **não** é próximo passo, porque a pessoa não pode resolver: aparece na linha de data (seção 9).

### O que mudou no seu dinheiro

Até 3 itens, nesta ordem, sem repetir ativo:

1. Provento anunciado ou pago desde o último pregão.
2. Ativo que mais pesou no resultado do dia, para cima ou para baixo, se passar de 0,1% da carteira.
3. Sinal novo em ativo que a pessoa tem: preço fora da faixa ou mudança de risco.

Nenhum item: "Nada importante mudou no último pregão."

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
- **Voltar** leva à origem (Carteira, Descobrir ou Início). Aberta por link direto, a página do ativo volta para Descobrir.
- **Busca** no topo do Início e do ativo; tecla `/` no desktop. Procura nos dois mercados e mostra o tipo ao lado do nome.

**Seletor Ações/Cripto.** Fica só em Descobrir, onde muda o conteúdo. A escolha é lembrada; o Perfil define a que abre primeiro. Na página do ativo, vale a URL. Mudam apenas:

| | Ações | Cripto |
|---|---|---|
| Moeda | R$ | US$, com "Preço em dólar" no título |
| Variação | no último pregão | em 24 horas |
| Comparação | Ibovespa | Bitcoin |
| Filtro por tipo e proventos | sim | não aparecem |

**Lugares reservados**, sem nada visível até existirem:

- **Mudanças** (impostos e regras): item em "O que mudou" com ícone `landmark`, que abre `/mudancas`. Quando a tela existir, entra na barra lateral depois de Ordens e, no celular, como linha no Perfil. A barra inferior continua com cinco itens.
- **Termômetro de sentimento:** bloco na página do ativo, logo abaixo de Sinais, no mesmo formato de lista. Frase, quantidade de textos e data. Nunca dentro da Faixa provável, porque não entra na previsão.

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
- **Ordem no celular, página do ativo:** preço e ações, Faixa provável, Na sua carteira, gráfico, Sinais, Proventos. A ordem do HTML deve ser esta, com a grade reposicionando no desktop, para o leitor de tela e o Tab seguirem a mesma sequência.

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

**Ocultar valores** (ícone de olho): troca valores em reais da carteira por `R$ ••••` e mantém porcentagens. Vale para todas as telas e fica salvo no aparelho.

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

1. **Frase:** "Em 1 mês, o preço deve ficar entre R$ 35,90 e R$ 41,20".
2. **Dez pontos:** 1 abaixo, 8 dentro, 1 acima. É a definição dos quantis 10 e 90. Os pontos são contagem e não indicam preços prováveis; por isso ficam igualmente espaçados.
3. **Gráfico:** a mesma faixa saindo do último fechamento. A largura à direita da linha tracejada é fixa; o texto embaixo diz o prazo.

A escolha de prazo (1 semana, 1 mês, 3 meses = 5, 21 e 63 sessões) muda a frase, os pontos **e** o gráfico. Padrão: 1 mês.

Com `is_fallback = true`, o título vira **Faixa histórica**, a frase vira "Pelo histórico, em 1 mês o preço costuma ficar entre…" e não há link para o placar ([exemplo](mockups/v4/estado-faixa-historica-celular-claro.png)).

## 8. Telas

Arquivos em `mockups/v4/{nome}-{desktop|celular}-{claro|escuro}.png`; protótipo com o mesmo nome.

| Tela · rota | Mockup | Pergunta | Regras próprias |
|---|---|---|---|
| Início `/` | `inicio` | Como está meu dinheiro? | Seção 2. Comparação em três barras do ano corrente. Carteira com menos de 30 dias: o título é "Desde 02/12", não "Em 2026" |
| Início sem carteira | `inicio-sem-carteira` | Como começo? | `/carteira` sem carteira mostra o mesmo convite, sem as listas |
| Descobrir `/descobrir` | `descobrir`, `descobrir-cripto` | O que existe no mercado? | Listas: Mais negociados, Maiores altas, Maiores baixas. Estado na URL: `mercado`, `tipo`, `lista`, `q`. 20 por vez. Altas e baixas só com ativos que negociaram mais de R$ 1 milhão no dia |
| Ativo `/ativo/{market}/{symbol}` | `ativo` | Quanto vale e o que pode acontecer? | "Na sua carteira" só aparece se a pessoa tem o ativo. FII: "por cota" no lugar de "por ação" |
| Ativo, modo avançado | `ativo-avancado` | | Acrescenta velas, médias, IFR, indicadores e a previsão em números. A chave vale para todos os ativos e fica nas preferências. Nada do modo simples some |
| Carteira `/carteira?aba=` | `carteira`, `-desempenho`, `-proventos`, `-raio-x` | O que tenho e como vai? | Valor sempre no topo. Posições ordenadas por valor. "Adicionar" abre a importação |
| Importar `/carteira/importar` | `importar`, `importar-conferir`, `carteira-importada` | Como trago minha carteira? | Escolher o arquivo já o envia. O tipo de relatório é detectado. Ativo não reconhecido não impede importar o resto |
| Cadastro manual `/carteira/lancar` | `cadastro-manual` | | "Já tenho" pede quantidade e preço médio, sem data. A mesma tela edita e exclui lançamento |
| Ordens `/ordens?tipo=` | `ordens`, `ordens-simuladas` | O que está pendente? | Abre em "Na corretora" se houver pendência; senão, na última usada |
| Nova ordem `/ordens/nova?market=&symbol=&modo=` | `ordem-nova`, `ordem-nova-preparar` | Quanto custa e o que muda? | Um formulário para os dois modos; trocar o modo mantém os dados. O resumo se atualiza a cada mudança e é a confirmação. Abre com um lote (100) ou, na venda, com o que a pessoa tem |
| Ordem `/ordens/{id}` | `ordem-preparada`, `ordem-simulada`, `ordem-executada` | O que faço agora? | Botão copiar por dado. "Já executei" vem preenchido com o que foi preparado |
| Placar `/placar` | `placar` | Dá para confiar? | Entrada pela Faixa provável. Menos de 100 previsões vencidas: mostrar "34 previsões vencidas, ainda é pouco para uma conclusão", sem os 100 pontos |
| Perfil `/perfil` | `perfil`, `perfil-apagar` | | Nome salva ao sair do campo; tema e chaves, na hora |
| Entrada | `login`, `login-erro`, `criar-conta`, `confirmar-email`, `senha-esqueci`, `senha-nova` | | Rotas atuais mantidas. Sem vídeo. Nunca confirmar se um e-mail existe |

**Proventos** separam "Anunciado" de "Pago" em texto. O total "Você vai receber" soma só os anunciados para os próximos 30 dias.

**Carteira só com relatório de Posição:** no lugar do gráfico de desempenho, até haver 5 pregões: "O rendimento começa a ser contado em 30/12/2026. Para ver o passado, importe também a Movimentação."

**Lote e fracionário:** quantidade fora de múltiplos de 100 em ação mostra "Vai pelo mercado fracionário. O código na corretora é ITUB4F." Na ordem pronta, o código copiado já leva o `F`. Os botões − e + andam de 1 em 1.

**Preferências que saem da tela:** telefone e avisos por e-mail ficam escondidos até existir envio (fase 9), sem apagar o que está salvo. "Velas de alta preenchidas" vai para o botão "Escolher", em Indicadores.

### Situação da ordem

| Estado na API | Texto | Ícone |
|---|---|---|
| `draft` | Rascunho | `pencil` |
| `confirmed`, `pending` | Aguardando + "Executa na abertura de 30/12, 10h" | `hourglass` |
| `handed_off` | Esperando você | `clipboard-list` |
| `filled` | Executada | `check` |
| `partially_filled` | Executada em parte + "30 de 50" | `check` |
| `cancelled` | Cancelada | `x` |
| `rejected` | Recusada + motivo | `x` |
| `expired` | Venceu | `clock` |
| `unknown` | Conferindo com a corretora | `refresh-cw` |

## 9. Estados

Cada bloco carrega e falha sozinho. Uma falha em Proventos não derruba Posições.

| Estado | Quando | O que mostrar | Mockup |
|---|---|---|---|
| Carregando | até 5 s | esqueleto com o formato final; nada nos primeiros 300 ms | `estado-carregando` |
| Atualizando | troca de período ou filtro | manter o anterior a 60% de opacidade | |
| API acordando | requisição sem resposta há 5 s | "Ligando o servidor", barra de 0 a 60 s e contagem. Consultar `/health` a cada 3 s e abrir sozinho | `estado-acordando` |
| Erro | 75 s sem resposta, sem rede ou 5xx | o que falhou, que os dados estão salvos e "Tentar de novo" | `estado-erro` |
| Indisponível | 503 com `detail` em uma rota | "… ainda não estão disponíveis", só naquele bloco, sem repetir a tentativa | `estado-indisponivel` |
| Dado atrasado | falta o fechamento de uma sessão já coletável (depois das 9h do dia seguinte) | linha de data com alerta e "no pregão de 23/12" no lugar de "no último pregão" | `estado-atrasado` |
| Vazio | sem ordens, sem resultado | o que é, por que está vazio, uma ação | `estado-vazio-ordens`, `estado-busca-vazia` |
| Arquivo recusado | formato, tamanho ou conteúdo | motivo exato e "Escolher outro arquivo" | `estado-arquivo-recusado` |
| Sem previsão | 404 ou ativo fora do universo | o bloco Faixa provável dá lugar a "Ainda não há histórico suficiente para uma faixa." Sinais sem itens somem | |
| Sessão vencida | 401 após renovar | volta ao login com aviso e retorna à mesma página depois | |
| Página inexistente | rota ou ativo | "Não encontramos esta página" + busca | |

A API pode estar acordando **e** a pessoa no login: a entrada usa o Supabase e não espera. O aviso só aparece depois, na tela que precisa da API.

Avisos rápidos (toast) só confirmam o que já terminou, com "Desfazer" quando existir. Somem em 6 s e pausam com ponteiro ou foco. Erro nunca vai em toast.

## 10. Textos

Português do Brasil, frase curta, "você". Botão começa com verbo e diz o resultado. Título em frase comum, sem caixa alta. Sem travessão, exclamação ou "ops".

| Termo técnico | Na tela | Ajuda (`?`) |
|---|---|---|
| Volatilidade | Oscilação: baixa, média, alta, muito alta | "Quanto o preço costuma variar. Baixa: menos de 25% ao ano. Média: até 40%. Alta: até 60%." |
| Intervalo de previsão | Faixa provável | "Faixa onde o preço deve terminar em 8 de cada 10 casos, segundo nosso modelo." |
| Data-com | Para receber, ter até | "Quem tem o ativo no fim deste dia recebe o provento. É a data-com." |
| Força relativa | Mais forte (ou mais fraco) que o Ibovespa | "Compara a variação dos dois no mesmo período." |
| Drawdown | Maior queda | "Do ponto mais alto ao mais baixo no período." |
| Beta | Se o Ibovespa cair 10% | "Estimativa pelos últimos 12 meses. Pode ser diferente na próxima queda." |
| Ordem a mercado / limitada | Preço do momento / Definir um limite | |
| Benchmark | o nome: CDI, Ibovespa | "CDI é a referência da renda fixa." |
| Provento | Proventos | "Dinheiro que o ativo paga: dividendo, JCP ou rendimento de FII." |

| Situação | Texto |
|---|---|
| Data em dia | Preços do fechamento de ontem, 29/12 |
| Data, depois de fim de semana | Preços do fechamento de sexta, 08/01 |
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
| Arquivo grande | "{nome}" passa de 5 MB. Baixe um período menor e importe em partes. |
| Nada novo no arquivo | Tudo deste arquivo já está na sua carteira. |
| Importação pronta | Carteira atualizada. 34 lançamentos importados. |
| Saldo simulado insuficiente | Faltam R$ 1.204,00 de saldo simulado. Diminua a quantidade. |
| Venda maior que a posição | Você tem 200 ITUB4. Informe até 200. |
| Falha ao confirmar ordem | Não sabemos se a ordem foi salva. Vamos conferir antes de tentar de novo. |
| Sinal de preço fora da faixa | O preço passou da faixa provável. Previmos até R$ 39,80 em 1 semana; fechou em R$ 40,15. |

Horários de Brasília, sem escrever o fuso. Datas `29/12`; com ano quando não for o corrente. "Hoje" e "ontem" sempre com a data.

## 11. Tarefas e passos

Passo é cada toque ou envio, a partir do Início, com a pessoa já dentro do app.

| Tarefa | Caminho | Passos |
|---|---|---:|
| Saber como está a carteira | abrir | 0 |
| Trazer a carteira, com o arquivo pronto | Importar da B3 → escolher arquivo → Importar 34 | 3 |
| Atualizar a carteira depois | Carteira → Adicionar → escolher arquivo → Importar | 4 |
| Lançar uma compra à mão, sem carteira ainda | Cadastrar à mão → ativo, quantidade, preço, data → Salvar | 6 |
| Ver a faixa provável de um ativo | buscar → escolher | 2 |
| Simular uma compra | buscar → escolher → Simular → quantidade → Confirmar simulação | 5 |
| Preparar uma ordem | buscar → escolher → Preparar ordem → quantidade → limite → Preparar ordem | 6 |
| Dizer que executou | Já executei → Atualizar carteira | 2 |
| Ver quanto vai receber | abrir | 0 |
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

- **axe-core**, regras A e AA: 40 páginas, dois temas, 1440 e 360 px. Nenhuma falha em 160 execuções.
- **Teclado:** todo controle recebe foco visível, percorrido com Tab nas 40 páginas.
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

"**Falta**" marca o que o plano da fase ainda não prevê. **Resolver no plano antes do back-end.**

| Tela · rota | Rotas da API | Falta |
|---|---|---|
| Todas | `/health`, `/freshness`, `/preferences` | F2: em `/freshness`, para a B3, `last_session`, `expected_session` e `sessions_behind`. `theme`, `default_market` e `advanced_mode` já estão no plano |
| Início | `/portfolios`, `/portfolios/{id}/summary`, `/income`, `/orders` | F3: `day_change`, `day_change_pct`, `session_date`; por posição, `day_contribution`; por período, `return_pct`, `cdi_pct`, `ibov_pct` e `start_date`. F3/F4: `GET /portfolios/{id}/signals`, para não consultar ativo por ativo. F3: data do último lançamento importado e itens não reconhecidos em aberto. F5: filtro `state` em `/orders` |
| Início sem carteira | listas do Descobrir | |
| Descobrir | `/assets?q=`, rota de listas da F2 | F2: cada linha com `symbol`, `name`, `asset_class`, `close`, `change_pct`, `financial_volume`, `volatility_level`, `trade_date`; paginação e `total`. Busca nos dois mercados em uma chamada |
| Ativo | `/assets/{m}/{s}`, `/bars`, `/events`, `/forecast`, `/signals`, posição em `/summary` | F2: `change_pct` no detalhe (hoje só há `last_bar`). F1: soma dos proventos em 12 meses. F4: `forecast` com `horizon_sessions`, `lower`, `median`, `upper`, `reference_price`, `reference_date`, `is_fallback`, `volatility`, `model_version`; sinal com `kind`, `reason_values`, `date`, `horizon_sessions` |
| Ativo avançado | acima | **F2: indicadores da B3.** `/features` só cobre cripto. Proposta: `GET /assets/{m}/{s}/indicators` com médias 20, 50 e 200, IFR 14, MACD, volatilidade anual, beta e maior queda. Enquanto não existir, mostrar só velas e a previsão em números |
| Carteira, Posições | `/summary` | F3: `asset_class`, `name`, `weight`, `day_change_pct`, `result_pct` por posição |
| Carteira, Desempenho | `/performance?period=` | F3: séries de carteira, CDI e IBOV já em % acumulada na mesma data inicial; `invested`, `market_value`, `income_received`, `total_result` |
| Carteira, Proventos | `/income` | F3: total por mês e lista futura com `status`, `payment_date`, `amount` |
| Carteira, Raio-X | `/risk` | F3: maior posição, pesos por setor, oscilação diária em % e em R$, maior queda com datas e quanto falta para o topo, queda estimada se o Ibovespa cair 10% |
| Importar | `/imports/preview`, `/imports` | F3: na prévia, `report_type`, contagens `new`, `existing`, `unrecognized`, linhas, e por item não reconhecido `source_symbol`, `quantity`, `first_date`, `suggested_symbol`; no envio, `resolutions[]`; `DELETE /portfolios/{id}/imports/{batch}` para desfazer |
| Cadastro manual | transações de `/portfolios/{id}` | F3: tipo "posição inicial" (quantidade e preço médio, sem data) |
| Nova ordem | `POST /orders` | **F5: `POST /orders/preview`** com `reference_price`, `reference_date`, `estimated_costs`, `total`, `weight_before`, `weight_after`, `balance_after`, `broker_symbol`, `lot_kind`, `executes_at`. Evita repetir a regra no navegador |
| Ordens | `/orders`, `/orders/{id}` | F5: `POST /orders/{id}/executed` com quantidade, preço e data, criando o lançamento; `reject_reason`; resumo da carteira simulada (livre, em ativos, resultado) |
| Placar | `/forecasts/scorecard` | F4: `hits`, `total`, `from`, `to`, o mesmo por horizonte, e as últimas vencidas com faixa e preço final |
| Perfil | `/preferences`, `/account/export`, `DELETE /account` | F3: contagem de ativos e ordens para a tela de apagar |
| Entrada | Supabase Auth | |

**Ponto de atenção para as fases 3 e 5:** uma ordem marcada como executada cria um lançamento, e o próximo arquivo da B3 traz a mesma compra. A impressão digital da linha não coincide. A prévia precisa casar por ativo, data, operação e quantidade e mostrar como "já estava na carteira".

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
