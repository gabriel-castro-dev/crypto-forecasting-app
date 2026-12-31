# Investclaro: design v5

30/12/2026 · Aprovado pelo mantenedor. É a **única fonte de regras de interface**. Substitui a [v4](archive/2026-12-30-design-v4.md).

- Valores visuais: [`tokens.css`](prototypes/v5/final/tokens.css). Aqui fica o uso.
- Telas: [`mockups/v5/final/`](mockups/v5/final/) (imagens) e [`prototypes/v5/final/`](prototypes/v5/final/) (HTML; abra `inicio.html`).
- Imagem e texto divergiram: vale o texto. Nomes, valores, jornais e manchetes das telas são inventados.
- De onde veio o visual: [três direções](2026-12-30-direcoes-v5.md).

[1 Princípios](#1-princípios) · [2 Linguagem visual](#2-linguagem-visual) · [3 Navegação](#3-navegação) · [4 Componentes](#4-componentes) · [5 Gráficos](#5-gráficos) · [6 Início](#6-início) · [7 Carteira](#7-carteira) · [8 Outras telas](#8-outras-telas) · [9 Estados](#9-estados) · [10 Textos](#10-textos) · [11 Acessibilidade](#11-acessibilidade) · [12 Dados](#12-dados) · [13 Pronto quando](#13-pronto-quando)

## 1. Princípios

1. **Resposta antes do gráfico.** A tela abre com o número ou a frase que responde à pergunta dela.
2. **Tudo que a pessoa tem.** Bolsa, renda fixa e fundos contam juntos. O que não deu para ler é dito ao lado do total.
3. **Poucos passos e linguagem comum.** Termo técnico só com ajuda (`?`) ou no modo avançado.
4. **Todo número diz de quando é.** Comparação só entra com o que ela significa em dinheiro.
5. **Estimativa não é promessa:** faixa, data, quanto cobre e a ressalva, sempre juntas.
6. **O app informa, a pessoa decide.** Nunca "compre", "venda" ou "aproveite". Sem confete nem contagem regressiva.
7. **Simulado não se confunde com real:** borda tracejada, selo "Simulado", verbo próprio e abas separadas. Nunca somam.

## 2. Linguagem visual

**A ideia:** blocos cheios, de cor chapada, que dizem o que o dinheiro é. Letra gorda, muito branco em volta, nenhuma moldura à toa.

### Cores por classe

Uma cor por classe, igual em bloco, quadradinho, etiqueta e aviso. O texto em cima usa sempre o par `on`.

| `asset_class` | Nome | Claro | Escuro |
|---|---|---|---|
| `fixed_income` | Renda fixa | `#0F3D4C`, texto branco | `#2F6F86`, branco |
| `stock` | Ações | `#F4866A`, petróleo | igual |
| `fii` | FIIs | `#93D6BF`, petróleo | `#9FE0CA`, petróleo |
| `fund` | Fundos | `#28789A`, branco | `#55A9D6`, `#08262F` |
| `etf` | ETFs | `#B9A8F0`, petróleo | `#C9BBF4`, petróleo |
| `bdr` | BDRs | `#FFE79A`, petróleo | `#FFDF85`, petróleo |
| cripto, índice ou sem classe | | `#D3DFE2`, petróleo | `#35525D`, claro |

Token: `--ic-class-{asset_class}` e `--ic-on-class-{asset_class}`.

- **Amarelo da marca** (`sun`): menu, mês atual, linha e aba selecionadas, "na carteira hoje" e projeção. Nunca como texto sobre branco.
- **Verde e vermelho** só em ganho e perda, sempre com sinal. O vermelho também marca erro, com ícone e frase.
- **Petróleo** é texto e botão principal no claro. No escuro, o botão principal é amarelo.

Daltonismo (todos os pares, OKLab × 100, mínimo 8): pior par 10,4 no claro e 8,5 no escuro. Visão comum: 15,4 e 13,8; a meta é 15, então **o nome da classe aparece sempre**, nunca só a cor.

### Letra

Gabarito, variável (400 a 900), licença SIL OFL 1.1. Hospedar no projeto com o arquivo da licença. Tamanhos e pesos nos tokens `--ic-fs-*`. Mínimo de 14,5 px. Colunas de número usam `tabular-nums`; o total grande, não. Texto corrido até 75 caracteres por linha.

### Forma, espaço e movimento

- Raio 14 no bloco grande, 10 em botão, campo, quadradinho e linha selecionada, 6 na etiqueta e no contador. Nada de pílula.
- **Bloco cheio** só para classe, conta do ano, ficha e convite. Título, número e lista ficam direto no fundo. Nunca bloco dentro de bloco, salvo quadradinho e resultado da conta.
- Sombra só no que flutua: sino, menu, folha e ficha por cima da lista.
- Espaço em múltiplos de 4; 44 px entre seções, 32 no celular.
- Transição de 160 ms em cor, `transform` e opacidade. Nada anima ao abrir. `prefers-reduced-motion` desliga tudo.
- Ícones Phosphor: `bold` no comum, `fill` no item atual. Ícone sozinho só em buscar, avisos, fechar, ocultar valores e adicionar (celular), com nome acessível.

**O que não fazer:** fundo creme, cartão branco com borda fina, ícone dentro de quadradinho claro, título em caixa alta, três cartões iguais, degradê (a faixa provável é a única exceção), traço colorido na lateral de um bloco.

### Marca

Arquivos em [`brand/`](brand/). Na barra lateral e na inferior, só o símbolo de uma cor (`simbolo-mono.svg`): petróleo sobre amarelo, amarelo sobre petróleo. Na entrada, a versão horizontal. Não recolorir de outro jeito, inclinar nem pôr sombra.

## 3. Navegação

| Item | Rota | Ícone |
|---|---|---|
| Início | `/` | `house` |
| Carteira | `/carteira` | `wallet` |
| Descobrir | `/descobrir` | `compass` |
| Ordens | `/ordens` | `receipt` |
| Notícias | `/noticias` | `newspaper` |
| Perfil | `/perfil` | `user` |

- **Computador:** barra lateral de 104 px, ícone com nome embaixo. **Amarela no claro, petróleo no escuro.** Perfil no rodapé, com o primeiro nome. O tema troca no Perfil.
- **Celular (até 767 px):** barra inferior de 74 px com os cinco primeiros itens. Perfil é o último botão do topo do Início.
- Mudanças de regra ficam em Notícias, no assunto "Regras e impostos"; só as aprovadas aparecem. Nada de "em breve".
- **Topo:** nome da carteira (abre a troca, "Renomear" e "Nova carteira"; com uma só carteira, o menu traz só "Renomear" e "Nova carteira"), buscar e avisos. Em tela interna: voltar e título.
- **Voltar** leva à origem. Aberta por link direto, a página do ativo volta para Descobrir.
- **Busca:** tecla `/`; procura nos dois mercados e mostra a etiqueta da classe.
- **Ações ou Cripto** só em Descobrir e Ordens. Cripto é mostrada como moeda ("BTC"), em US$, com o dia fechando às 21h, comparada com o Bitcoin, e só simula ordem.
- Redirecionamentos antigos continuam (`/graficos`, `/previsoes`, `/mercado`, `/preferencias`, e `/mudancas`, que abre "Regras e impostos").

| Largura | O que muda |
|---|---|
| a partir de 1700 (monitor de 1080p) | tudo 12,5% maior e conteúdo de até 1656, com margem de 72 em 1920. Regras abaixo |
| de 1361 a 1699 | conteúdo de até 1256 com margem de 40; ficha do papel ao lado da lista |
| 768 a 1360 | margem de 32; ficha por cima da lista; "2026 em uma conta" com o texto embaixo. Até 1099, uma coluna, e a lista esconde "Você aplicou" |
| até 767 | margem de 16; lista de duas linhas; ficha em tela cheia |

**Monitor grande (`big`, 1700):** a letra da raiz passa de 16 para 18 px, e de 1920 a 2240 cresce até 21; acima disso o conteúdo fica centralizado. Por isso toda medida de tela é em `rem`, e gráfico converte com `utils/scale.ts`. O espaço que sobra vai para: colunas da lista da Carteira, ficha de 24rem, gráficos mais altos, "Vai cair na conta" com linhas altas quando está sozinha ao lado das barras, e duas colunas nos assuntos de Notícias e em Informar taxas. Formulário e texto corrido continuam estreitos. Ordem e conteúdo não mudam.

## 4. Componentes

| Componente | Base Nuxt UI | Regra |
|---|---|---|
| **Quadradinho** | próprio | 62 × 56, raio 10, cor da classe. **Diz algo:** dia e mês, se há data; senão, o código do papel; senão, uma palavra ("Taxa"). Em lista curta, 52 × 50. Nunca só um ícone |
| **Etiqueta do papel** | `UBadge` | 25 px, raio 6, código na cor da classe. Em Descobrir e na busca, traz a classe ("Ação") |
| **Bloco de classe** | próprio, `button` | nome e peso no topo; valor e resultado embaixo. **É o subtotal**: altura das linhas da classe, mínimo de 112 px. Tocar filtra (`aria-pressed`, contorno amarelo); tocar de novo mostra tudo. No celular, faixa acima das linhas |
| **Tabela agrupada** | própria | linhas de 56 px ao lado do bloco da classe; divisória só entre linhas. Linha inteira clicável. Selecionada: fundo amarelo, `aria-current`. Uma linha de total no fim, em `surface-2` |
| **Ficha do papel** | `USlideover` ou coluna | topo na cor da classe, com nome, valor e data; depois o que vem aí, o prazo e os dados. Fecha com `Esc` e devolve o foco à linha |
| **Para ver agora** | próprio | quadradinho + título + uma frase + ações. Até 3; 2 no celular. Só o primeiro botão da lista é principal |
| **Sino** | `UPopover`; folha no celular | regras em [Avisos](#avisos) |
| **Conta** | próprio | bloco `surface-2`; termos com sinal; resultado em bloco amarelo. No celular, um termo por linha |
| Botão principal | `UButton` solid | 44 px, raio 10. Um por bloco |
| Botão secundário | `UButton` soft | fundo `surface-2`, sem borda |
| Botão de texto, link | `UButton` link | sublinhado, afastado 3 px |
| Botão de apagar | `UButton` soft | texto `down`; nunca preenchido |
| Abas | `UNavigationMenu` | links; atual em bloco amarelo, com `aria-current="page"`. No celular, rolam para o lado |
| Opções (2 a 5) | `URadioGroup` | trilho `surface-2`, raio 10; escolhida em bloco amarelo |
| Campo | `UFormField` + `UInput` | rótulo sempre visível; 48 px; borda de 1,5 px `border-strong`; ajuda embaixo |
| Escolher ativo | `UInputMenu` | por nome e código |
| Chave | `USwitch` | vale na hora, com texto ao lado |
| Faixa de aviso | `UAlert` | atenção em `unread`; erro em `error-bg`, com ícone e ação |
| Ajuda `?` | `UPopover` | 28 px visíveis, 44 de alvo; até duas frases |
| Data do dado | próprio | texto em `text-2`; atrasada, faixa de atenção |

| Estado | Botão | Campo | Linha ou opção |
|---|---|---|---|
| Ponteiro | principal: `primary-hover`; secundário: `secondary-hover` | igual | `surface-2` |
| Foco | anel de 3 px `focus`, afastado 2 | igual | igual |
| Pressionado | `scale(.98)` | | |
| Desligado | `surface-2`, `text-2`, `aria-disabled` | igual | esconder a opção |
| Enviando | ícone girando + "Salvando…", `aria-busy` | bloqueado | |
| Erro | volta ao normal; aviso acima | borda `error` de 2 px + ícone + frase | |

**Variação:** `+1,12%`, `−2,14%`, `0,00%` sem cor. Sinal de menos `−` (U+2212). Sem dado: "Sem dado", nunca `0`.

**Ocultar valores** (olho ao lado do total) vale em todas as telas e fica no aparelho. Troca por `R$ ••••`:

| Esconde | Continua visível |
|---|---|
| total e variação em reais; quantidade, valor, preço médio e resultado de cada papel; proventos da pessoa; valores dentro de frases; ordens, carteira simulada, vendas e prejuízo; os números do eixo | porcentagens; preço de mercado; provento por ação ou cota; o que a pessoa acabou de digitar |

Os gráficos continuam: as barras do mês passam a porcentagem, e "Para onde pode ir" fica sem eixo e só com porcentagens. No resumo da ordem, o botão principal vira **Mostrar valores**: ninguém confirma sem ver o total.

## 5. Gráficos

- Um eixo, grade fina e contínua. Título diz o assunto; a frase ao lado, a conclusão. **Nunca dois gráficos seguidos** sem uma lista ou conta no meio.
- Todo gráfico tem os mesmos dados em texto: valores escritos nas barras, ou **Ver como tabela** nas linhas.
- Ponteiro, toque e setas mostram data e valores no mesmo balão. Arrastar o dedo não trava a rolagem.
- Lightweight Charts não lê variável CSS: ler com `getComputedStyle` e reaplicar com `applyOptions` ao trocar o tema.

| Gráfico | Regra |
|---|---|
| **Quanto rendeu em cada mês** | `result + income` do mês. Barra verde para cima, vermelha para baixo, valor na ponta. Embaixo, mês e valor da carteira em mil. Mês atual em bloco amarelo. 12 meses; 6 no celular |
| **O que mexeu** | barras para os dois lados do zero, em reais, da maior alta à maior queda. Até 6 papéis; 5 no celular. Com menos de 2 papéis de bolsa, some |
| **Para onde pode ir** | regras abaixo |
| **Desempenho** | carteira 3 px `line`; CDI 2 px `line-2`; Ibovespa 2 px tracejado `line-3`. Nome e valor na ponta |
| **Preço do ativo** | linha `line` e a mesma faixa amarela; velas só no modo avançado |

### Para onde pode ir

Uma linha do tempo: o passado, o sol no hoje e a faixa provável até 3 meses.

- **O que você tem:** linha `line` com ponto em cada mês. **O que você colocou:** linha `line-2`. Entre as duas, área `area`: é o que rendeu.
- **Hoje:** círculo amarelo com halo e uma linha vertical.
- **Faixa:** de `range-from` a `range-to`, borda `range-edge`, e o meio pontilhado. Passa pelos pontos de 1 e de 3 meses.
- **Na ponta:** "Se subir, +7,0%", "No meio, +2,0%", "Se cair, −4,5%", com o valor em reais. Meio em zero: "No meio, igual a hoje". Se o limite de baixo não é queda em algum prazo: "No pior caso provável" e "No melhor caso provável". No celular, os três ficam embaixo.
- **Conta:** total de hoje + `lower_change`, `middle_change` ou `upper_change`. O que não tem projeção entra parado. A porcentagem é sobre o total.
- **Texto, sempre:** é estimativa e não promessa; o acerto medido ("nos testes com o passado, os preços ficaram dentro da faixa em cerca de 3 de cada 4 vezes"), e não o alvo de 80%; faixa e data de 1 mês; quanto da carteira cobre e o que ficou parado; não conta depósitos novos.

| Situação | O que fazer |
|---|---|
| Carteira com poucos meses | começa no primeiro mês com dinheiro; não desenhar meses vazios |
| Um mês só | sem linha do passado: o sol e a faixa |
| Sem projeção, ou `represents_portfolio` falso | título "Como sua carteira chegou até aqui", sem faixa, e o motivo no texto |
| Linhas quase iguais | normal em carteira nova; não esticar o eixo para separar |
| Eixo | começa no primeiro valor redondo abaixo do menor ponto, não em zero; os números ficam sempre visíveis |

### Faixa provável de um ativo

Na página do ativo, nesta ordem: a **frase** ("Daqui a 1 mês, o preço deve estar entre R$ 35,90 e R$ 41,20"), os **dez pontos** (1 abaixo, 8 dentro, 1 acima; em ações, no prazo de 3 meses, quatro pontos com o acerto medido: 3 dentro, 1 fora) e o **gráfico**. Embaixo, o acerto daquele prazo, com link para o Placar. Prazos: 1 semana, 1 mês e 3 meses; em cripto, 1, 3 e 7 dias, sem acerto. Com `is_fallback`, o título é **Faixa histórica** e a frase começa por "Pelo histórico".

## 6. Início

**Pergunta:** quanto tenho, por que mudou, o que preciso fazer e para onde vai?

| Ordem | Bloco | Celular |
|---|---|---|
| 1 | Total, variação do último pregão e o porquê, data dos valores | 1 |
| 2 | Para ver agora, à direita | 2 |
| 3 | Quanto rendeu em cada mês | 3 |
| 4 | 2026 em uma conta | 4 |
| 5 | Para onde pode ir em 3 meses | 5 |
| 6 | Vai cair na conta, à direita | 6 |
| 7 | O que mexeu no último pregão, à direita | 7 |

Mockups: [computador](mockups/v5/final/inicio.png) · [escuro](mockups/v5/final/inicio-escuro.png) · [celular](mockups/v5/final/inicio-celular.png) · [sino](mockups/v5/final/inicio-sino.png) · [carteira pequena](mockups/v5/final/inicio-pequena.png) · [sem projeção](mockups/v5/final/inicio-sem-projecao.png).

- **Porquê do dia:** até três papéis, os que mais pesaram. "ITUB4 puxou para cima; PETR4 e WEGE3 seguraram."
- **Carteira pequena:** sem "O que mexeu", "Vai cair na conta" sobe para o lado do gráfico, as barras crescem e "Para onde pode ir" usa a largura toda. Meses antes do começo ficam vazios, com "Sua carteira começou em março."
- **2026 em uma conta:** valor em 31/12 + o que colocou + o que rendeu − proventos que foram para a conta = hoje. Começo zero e proventos zero somem. Meses e conta usam o mesmo "rendeu". A frase do CDI só aparece com o valor em reais.
- Quando o ano conta papéis que já saíram, o texto diz "Conta também o que você já vendeu ou resgatou."
- **Vai cair na conta:** proventos anunciados e vencimentos, os quatro mais próximos. Com mais de 10 meses pela frente, a linha diz o ano. Valor de vencimento leva "estimado".

### Para ver agora

O primeiro que for verdade, até três:

| # | Situação | Quadradinho | Título | Ações |
|---|---|---|---|---|
| 1 | Ordem preparada sem resposta | código | Você já executou esta ordem? | Já executei · Ver ordem |
| 2 | Ordem preparada que venceu, uma vez | código | Esta ordem venceu. Você chegou a executar? | Já executei · Não executei |
| 3 | Mês fechado com ganho e prazo aberto | data do prazo | Suas vendas de novembro tiveram ganho | Ver vendas · Já resolvi |
| 4 | Fundo ou ativo não reconhecido | "Fundo" ou código | Qual destes é o seu fundo? | Responder |
| 5 | Desdobramento fora da carteira | código | O valor de MGLU3 pode estar errado | Conferir · Importar da B3 |
| 6 | Quantidade diferente da B3 | código | Uma quantidade não bate | Conferir |
| 7 | Título vence em até 30 dias | data | Sua LCI do Banco Litoral vence em 23 dias | Ver a LCI |
| 8 | Papel sem taxa | "Taxa" | Falta a taxa de 2 papéis | Informar taxas |
| 9 | Risco de um papel mudou | código | PETR4 está oscilando mais que o normal | |
| 10 | Último lançamento há mais de 45 dias | "Carteira" | Sua carteira mudou desde novembro? | Atualizar · Não mudou |

Dado atrasado não entra: a pessoa não pode resolver. "Não mudou" esconde por 45 dias. Sem item, a seção some e "Vai cair na conta" sobe.

### Avisos

Painel do sino, três grupos nesta ordem:

1. **Para ver agora:** só quadradinho e título, porque o texto já está no Início.
2. **Novidades da sua carteira:** proventos, fatos relevantes, mudanças de regra e preço fora da faixa. Diz o efeito na carteira: "Você deve receber R$ 63,00 em 14/01."
3. **Nos jornais:** manchete inteira e o **nome do jornal** embaixo. Abre em outra aba. Até três. A manchete não vira recomendação nem explica preço.

Não lido: fundo `unread` e título mais forte. O contador soma os não lidos e some com zero; acima de 9, "9+". "Marcar todos como lidos" fica no topo. O painel rola por dentro. Sem push e sem aviso de variação do dia. Vazio: "Nenhum aviso. Proventos, vencimentos e notícias da sua carteira aparecem aqui." Com 503: sem contador e "Avisos ainda não disponíveis".

## 7. Carteira

**Pergunta:** o que eu tenho e quanto vale cada parte?

Abas: **O que tenho** · Desempenho · Proventos · Risco · Vendas e imposto. Cada uma tem endereço próprio.

| Tela | Mockup | Regras |
|---|---|---|
| O que tenho | [computador](mockups/v5/final/carteira.png) · [escuro](mockups/v5/final/carteira-escuro.png) · [celular](mockups/v5/final/carteira-celular.png) · [pequena](mockups/v5/final/carteira-pequena.png) | blocos de classe à esquerda, papéis à direita. Classes e papéis do maior valor para o menor. Colunas: Papel, Você aplicou, Vale hoje, Resultado, variação do dia, Peso |
| Detalhe | [computador](mockups/v5/final/carteira-detalhe.png) · [celular](mockups/v5/final/carteira-detalhe-celular.png) | ficha; papel de bolsa tem ainda "Ver a página de ITUB4" e "Lançar compra ou venda" |
| Desempenho | [computador](mockups/v5/final/carteira-desempenho.png) · [celular](mockups/v5/final/carteira-desempenho-celular.png) | frase com o resultado em reais, linhas e a tabela do período |
| Proventos | [computador](mockups/v5/final/carteira-proventos.png) · [celular](mockups/v5/final/carteira-proventos-celular.png) | futuros antes dos recebidos; "Anunciado" e "Pago" em texto |
| Risco | [computador](mockups/v5/final/carteira-risco.png) · [celular](mockups/v5/final/carteira-risco-celular.png) | abre com a frase da maior posição, sem julgar |
| Vendas e imposto | [computador](mockups/v5/final/carteira-imposto.png) · [celular](mockups/v5/final/carteira-imposto-celular.png) | regras em [8](#vendas-e-imposto) |

- O título da coluna do dia é a data do pregão ("29/12"), ou "Hoje" com preço do dia. Renda fixa e fundo ficam em branco nela.
- O peso é sobre o total de tudo, não só da bolsa.
- **Segunda linha do papel:** renda fixa, "Banco Serrano, vence 14/06/2027"; fundo, "3.812,407 cotas × 1,7483 em 29/12"; bolsa, "Itaú Unibanco, 200 × 38,42".
- **Só bolsa:** sem renda fixa nem fundo, uma linha junto da data diz "Este total é só da bolsa" e leva a Enviar arquivos.
- **Taxa calculada** (arredondada, porque é uma conta aproximada) aparece na ficha do papel ("94% do CDI, calculada pelo app"), com "Corrigir a taxa". Na lista, não.
- **Sem taxa** (`basis: cost`): vale o aplicado, com "valor aplicado" embaixo, e "Informar taxa" no lugar do resultado.
- **Fundo sem história completa:** resultado "Sem dado", com ajuda.
- **Adicionar:** "Enviar arquivos", "Lançar compra ou venda" e "Lançar renda fixa ou fundo".
- **Resultado** não conta proventos; **Rendeu** conta. As notas de rodapé dizem isso.

## 8. Outras telas

| Tela · rota | Mockup | Regras |
|---|---|---|
| Descobrir `/descobrir` | [computador](mockups/v5/final/descobrir.png) · [celular](mockups/v5/final/descobrir-celular.png) | mesma estrutura da v4. Listas: Mais negociados, Maiores altas, Maiores baixas. Estado no endereço. 20 por vez. Altas e baixas só acima de R$ 1 milhão no dia. Etiqueta da classe em cada linha |
| Ativo `/ativo/{market}/{symbol}` | [computador](mockups/v5/final/ativo.png) · [celular](mockups/v5/final/ativo-celular.png) | mesma estrutura da v4. Celular: preço e ações, Por que mexeu?, Faixa provável, Na sua carteira, gráfico, Sinais, Notícias, Proventos. "Na sua carteira" só para quem tem |
| Ordens `/ordens` | [computador](mockups/v5/final/ordens.png) · [celular](mockups/v5/final/ordens-celular.png) | abas "Para a corretora" e "Simulação" |
| Nova ordem `/ordens/nova` | [computador](mockups/v5/final/ordem-nova.png) · [celular](mockups/v5/final/ordem-nova-celular.png) | um formulário para simular e preparar; trocar mantém os dados; o resumo é a confirmação |
| Enviar arquivos `/carteira/importar` | [computador](mockups/v5/final/importar.png) · [celular](mockups/v5/final/importar-celular.png) | três cartões, um por arquivo, com o caminho para baixar. [Com parte enviada](mockups/v5/final/importar-enviados.png), o cartão troca o caminho pelo nome do arquivo e o selo "Enviado" |
| Conferir envio | [computador](mockups/v5/final/importar-conferir.png) · [celular](mockups/v5/final/importar-conferir-celular.png) | tudo em uma tela: o que entra, por classe; perguntas; o que ficou de fora |
| Informar taxa | [computador](mockups/v5/final/informar-taxa.png) · [celular](mockups/v5/final/informar-taxa-celular.png) | vários papéis de uma vez; "Não sei" é resposta válida |
| Entrar e criar conta | [entrar](mockups/v5/final/entrar.png) · [celular](mockups/v5/final/entrar-celular.png) · [criar conta](mockups/v5/final/criar-conta.png) · [celular](mockups/v5/final/criar-conta-celular.png) | nunca confirmar se um e-mail existe |
| Perfil, Mudanças, Placar, lançar, conferir diferença, senha, apagar conta | estrutura dos [mockups v4](mockups/v4/) | trocar só componentes e tokens. O Perfil ganha o tema: sistema, claro ou escuro |

### Enviar e conferir arquivos

Recomendar sempre **todos juntos**: um completa o outro. Falta algum: a pessoa segue assim mesmo.

| Arquivo | O que traz | Caminho, conferido com a pessoa em 30/12/2026 |
|---|---|---|
| **Movimentação**, B3, `.xlsx` | a história: compras, vendas, proventos | Área do Investidor → Extratos → Movimentação → Filtrar o maior período → Excel |
| **Posição**, B3, `.xlsx` | valor e vencimento da renda fixa | Área do Investidor → Minha carteira → Visão geral → **Ir para posição**, no fim da página → Excel |
| **Extrato de fundos**, banco, `.pdf` | os fundos, que a B3 não mostra | extrato de movimentação de fundos do banco, em PDF. Por enquanto, só o do Inter |

- Até 5 MB por planilha e 2 MB por PDF. O tipo é detectado. Escolher já lê; nada é salvo antes de "Conferir".
- **Qual destes é o seu fundo?** Nome do extrato, até cinco opções com CNPJ e tipo, e "Nenhum destes". Sem resposta, o fundo entra com o valor do extrato e a pergunta volta em Para ver agora.
- **Taxa da renda fixa:** a B3 não informa. Com Movimentação e Posição, o app costuma deduzir e mostra **"calculada"**, com "Corrigir" ao lado. A corrigida vale sempre mais que a calculada. "Informar taxa" aparece só quando não deu para calcular, e nunca impede o envio.
- Uma pendência não trava o resto. Linha recusada aparece com o motivo. Planilha e PDF enviados juntos desfazem juntos.
- **Informar taxa:** como rende (% do CDI, CDI +, prefixado, IPCA +, Selic +) e o número. Em % do CDI, menos de 20 é recusado: "110 quer dizer 110% do CDI".

### Ordens: simulado e real

| | Simulado | Real |
|---|---|---|
| Borda do resumo e da linha | tracejada | nenhuma |
| Selo | "Simulado" | nenhum |
| Título | "Simulação confirmada", "Simulação executada" | "Ordem pronta", "Ordem executada" |
| Botão | "Confirmar simulação", "Cancelar simulação" | "Preparar ordem", "Cancelar ordem" |
| Só aqui | saldo simulado | copiar dados e "Já executei" |
| Leitor de tela | linha começa com "Simulação:" | |

- **Lote:** até preparar, nada. De 1 a 99: "Vai pelo mercado fracionário. O código na corretora é ITUB4F." Misto: "Na corretora são duas ordens", cada uma com código e quantidade para copiar.
- "Já executei" abre com a quantidade e a data de hoje; o preço do limite vem com "Troque pelo preço da nota". Ordem vencida guarda "Já executei" no histórico.
- **Sem resposta do servidor:** o formulário trava e o botão vira **Conferir**, que reenvia com a mesma chave. Lançar compra ou venda segue igual.
- Simulação em ações executa na abertura; em cripto, às 21h. Contas separadas.

| Estado na API | Texto |
|---|---|
| `draft` · `confirmed`, `pending` | Rascunho · Aguardando + "Executa na abertura de 04/01, 10h" |
| `handed_off` · `filled` · `partially_filled` | Falta executar · Executada · Executada em parte + "30 de 50" |
| `cancelled` · `rejected` · `expired` · `unknown` | Cancelada · Recusada + motivo · Venceu · Conferindo com a corretora |

### Proventos

"Você vai receber" soma só os anunciados para os próximos 30 dias. O valor grande é o líquido, com "R$ 35,50 antes do imposto" embaixo.

| Tipo | Regra | O que mostrar |
|---|---|---|
| JCP | 17,5% na fonte para pagamentos desde 01/01/2026; 15% antes | líquido + "antes do imposto" |
| Dividendo de empresa brasileira | sem retenção até R$ 50 mil no mês, da mesma empresa; acima, 10% sobre o total | valor cheio; acima do limite, "antes do imposto" |
| Rendimento de FII | isento para pessoa física, nas condições da lei | valor cheio |
| BDR e outros | sem regra modelada | "antes do imposto" na linha **e** no total |

Fontes legais e data da conferência: [v4, seção 8](archive/2026-12-30-design-v4.md#8-telas). Alíquota e data ficam no servidor, nunca na tela.

### Vendas e imposto

Ordem: lembrete (só com prazo aberto) · mês, com setas · vendido contra o limite de R$ 20 mil · resultado por grupo · ficou fora da conta · prejuízo a compensar · outros meses · link do ReVar.

- A barra do limite usa `line`, com traço no limite. Texto: "Dentro do limite" ou "Acima do limite". Sem verde, vermelho, porcentagem ou "quanto falta".
- Nunca mostrar valor a pagar, "você deve" ou "ainda pode vender". "Ganho depois do prejuízo" leva "Não é o valor do imposto."
- Venda sem custo conhecido: "Não calculado", nunca R$ 0,00, e o selo "Conta parcial".
- Casos especiais (mais de uma carteira, bonificação, ETF de renda fixa, day trade, unit): textos da [v4, seções 8 e 10](archive/2026-12-30-design-v4.md#10-textos), que continuam valendo.

### Notícias na página do ativo

- **Por que mexeu?** só com variação forte na última sessão. Abre com o fato e a comparação com o índice; depois, até 3 textos, documentos oficiais primeiro, com "Saíram perto dessa data. Isso não quer dizer que foram a causa." Nunca "por causa de" ou "após".
- **Notícias e documentos:** 3 itens, "Mostrar mais" de 10 em 10. Manchete inteira, jornal e data; abre em outra aba, com `rel="noopener noreferrer"`. Texto puro, nunca `v-html`.
- 503 ou erro: os dois blocos somem.
- **Tom das notícias e humor do mercado:** não existem até o sentimento passar no teste ([ADR 0013](../adr/0013-noticias-e-sentimento.md)).

### Notícias `/noticias`

> Aprovada pelo mantenedor em 30/12/2026.

**Pergunta:** como foi o dia, o que mexeu com o meu dinheiro e o que mais está acontecendo?

Mockups: [computador](mockups/v5/noticias/noticias.png) · [escuro](mockups/v5/noticias/noticias-escuro.png) · [celular](mockups/v5/noticias/noticias-celular.png) · [carteira pequena](mockups/v5/noticias/noticias-pequena.png) · [sem pregão](mockups/v5/noticias/noticias-sem-pregao.png) · [Dividendos](mockups/v5/noticias/noticias-dividendos.png) · [Início com o resumo](mockups/v5/noticias/inicio-resumo.png) · [no celular](mockups/v5/noticias/inicio-resumo-celular.png). HTML em [`prototypes/v5/noticias/`](prototypes/v5/noticias/).

| Ordem | Bloco | Quantos | Celular |
|---|---|---|---|
| 1 | O dia: título, efeito na carteira, data, Ibovespa, dólar, altas e baixas | 4 altas e 4 baixas | 3 e 3 |
| 2 | Assuntos: Tudo, Da sua carteira, Dividendos, Economia e mundo, Analistas, Regras e impostos | links com endereço próprio (`?assunto=`) | rolam para o lado |
| 3 | Da sua carteira | 4 | 3 |
| 4 | Dividendos anunciados, à direita | até 3 seus e 2 de outras | igual |
| 5 | Economia e mundo | 6, em duas colunas | 3 |
| 6 | O que dizem os analistas | 3 | 2 |
| 7 | Regras e impostos, à direita | 2 | 2 |

O resto fica no assunto, de 10 em 10, com "Mostrar mais". Os outros assuntos abrem sem o bloco do dia.

**O dia em uma linha** (gráfico próprio; de 1200 px para cima)

- Uma linha só, do vermelho ao verde, que se encontram no zero. O sol é o Ibovespa. Em cima, os extremos da bolsa; embaixo, até 6 papéis da pessoa, os que mais mudaram o valor da carteira em reais.
- A posição é a variação. O ponto marca o lugar exato; a etiqueta se afasta só o bastante para não cobrir a vizinha, sem trocar a ordem, e um fio liga as duas. Sempre uma fileira de cada lado.
- Papel repetido nos dois lados fica nos dois. Toda etiqueta traz o valor escrito e abre a página do ativo. São duas listas com nome para o leitor de tela, da maior alta à maior queda.
- Abaixo de 1200 px, duas listas: "Subiram mais" e "Caíram mais".
- Altas e baixas seguem o corte de Descobrir: só acima de R$ 1 milhão no dia.
- O dólar leva sinal, mas não verde nem vermelho: subir ou cair não é ganho nem perda para todo mundo.

| Situação | Título | Embaixo |
|---|---|---|
| Pregão de ontem | A bolsa subiu 0,21% ontem | "Pregão de terça, 29/12. O resumo de hoje sai depois do fechamento." |
| Depois do fim de semana | A bolsa caiu 0,84% na sexta | "Pregão de sexta, 08/01." |
| Dado do próprio dia já disponível | A bolsa subiu 0,21% hoje | "Pregão de hoje, 30/12, já fechado." |
| Menos de 0,05% | A bolsa ficou parada ontem | |
| Sem pregão | Hoje a bolsa não abre | motivo, quando volta e "Os números abaixo são do último pregão" |
| Noite do pregão, só com manchetes | A bolsa já fechou hoje; de madrugada, "Como foi a bolsa ontem" | "Os números entram de manhã. Por enquanto, veja o que os jornais publicaram." Até 3 manchetes, sem os números do pregão anterior |
| Sem carteira, ou sem papel de bolsa | igual | a frase do efeito e a fileira de baixo somem |

- **Efeito na carteira:** "A sua parte na bolsa subiu 0,26%: +R$ 106,48." Compara bolsa com bolsa; renda fixa e fundos ficam fora. Com um papel só: "O seu BOVA11 foi junto". Se foi ao contrário do índice: "O seu BOVA11 foi para o outro lado". Com valores ocultos, fica só a porcentagem.

**Manchetes**

- Manchete inteira, jornal, dia e hora. Abre em outra aba, com ícone, texto para leitor de tela e `rel="noopener noreferrer"`. Texto puro. Sem foto e sem resumo nosso.
- **Quadradinho:** código do papel, na cor da classe; em economia e mundo, uma palavra: Juros, Inflação, Dólar, Petróleo, Guerra, EUA, China, Contas, Bolsa, Crédito, Bancos. Sem palavra reconhecida, "Mundo" ou "Brasil".
- **Cor em economia:** só tem cor o assunto que costuma mexer com algo que a pessoa tem, e a linha diz o quê: "Pode mexer com PETR4." Sai de uma tabela fixa de assunto para classe ou papel, nunca da leitura da manchete. O resto é neutro. Sempre "pode mexer", nunca "vai", "por causa de" ou "por isso".
- A mesma manchete aparece uma vez só, na primeira seção em que couber.
- **Nenhuma cita a carteira** (só ETF, fundo e renda fixa): o bloco vira "O que pode mexer com o que você tem", explica que nada citou os papéis em 7 dias e traz os assuntos ligados às classes dela. Sem nenhum desses, o bloco some e Economia e mundo sobe.
- **Analistas:** bloco `surface-2`, o jornal antes da manchete e o aviso "É a opinião deles, publicada pelos jornais. Não é recomendação do Investclaro." Nunca no sino nem no Início.

**Dividendos anunciados**

- Quadradinho com o dia do **pagamento**; sem data, "Sem data". "Para você" primeiro, com o valor por ação e o total, já sem o imposto. Depois, outras empresas, com o valor antes do imposto.
- "Ter até" é informação, não convite: sem contagem de dias, sem destaque de cor, sem ordenar por quem paga mais. A nota diz que o preço costuma cair no dia seguinte.
- Conta anúncios dos últimos 15 dias, e não 7: a B3 costuma publicar dias depois da decisão da empresa.
- O assunto Dividendos abre a tabela com tipo, valor, ter até, pagamento e o que a pessoa recebe; "Todas" ou "Só o que tenho". No celular, cada linha vira a do bloco. Embaixo, "Nos jornais": a manchete de um dividendo costuma sair dias antes do valor oficial.

**Início:** uma linha embaixo da data dos valores: "Ibovespa +0,21%, dólar −0,35%. Ver o dia". Ocupa cerca de 30 px. Sem altas, baixas ou manchetes, que ficam em Notícias. Com dado de outro dia que não o dos valores, a linha some.

**Estados:** cada seção carrega e falha sozinha. Sem preço do dia: o título vira "Notícias" e a tela começa nos assuntos. Sem notícia no assunto: "Nada novo sobre este assunto nos últimos 7 dias." Coleta parada há mais de 24 h: faixa "Notícias paradas desde 28/12, 20:40." Falha em mais de uma lista de notícias vira um aviso só. Com 503: "Notícias ainda não estão disponíveis", e o bloco do dia continua. Com menos de duas mudanças aprovadas, as manchetes de imposto completam "Regras e impostos".

| Dado | Situação |
|---|---|
| Ibovespa, dólar, altas e baixas do último pregão, com a data | rota nova |
| Data e motivo do dia sem pregão, próxima abertura | calendário da B3, rota nova |
| Variação do dia por papel, em % e em reais | já existe em `/summary` |
| Notícias com assunto, palavra do quadradinho, papéis citados, tipo (jornal ou documento) e hora da última coleta | `feat/noticias-mercado` |
| Proventos anunciados de todo o mercado, com valor antes do imposto, ter até, pagamento e dia do anúncio | rota nova; "você recebe" vem de `/income` |

**De onde veio:** a M1 separa [notícias dos papéis e notícias da economia](https://help.m1.com/en/articles/12315347-news-snapshot) e avisa que carteira de ETF vê mais economia; o Investidor 10 organiza as [notícias por assunto](https://investidor10.com.br/noticias/) e deixa ver os [dividendos](https://investidor10.com.br/acoes/dividendos/) só do que a pessoa tem. Só a organização serviu de referência.

### Mudanças de regra

Assunto "Regras e impostos" de Notícias, com as manchetes de imposto embaixo; o detalhe é `/mudancas/{id}`. Lista: "Podem afetar sua carteira" e "Outras mudanças", da mais próxima para a mais distante, com "Vai valer em {data}" ou "Vale desde {data}". Detalhe: o que muda, para quem, a partir de quando, o que fazer, fonte oficial e "Conferido em {data}". "Pode afetar", nunca "afeta". Não espera a API.

## 9. Estados

Cada bloco carrega e falha sozinho. Falha em Proventos não derruba o total.

| Estado | O que mostrar | Mockup |
|---|---|---|
| Sem carteira | convite no lugar do Início e da Carteira: enviar arquivos ou lançar à mão, e o que a pessoa verá | [computador](mockups/v5/final/inicio-sem-carteira.png) · [celular](mockups/v5/final/inicio-sem-carteira-celular.png) |
| Carregando, até 5 s | blocos cinza com o formato final, sem brilho passando; nada nos primeiros 300 ms | [Início](mockups/v5/final/inicio-carregando.png) · [Carteira](mockups/v5/final/carteira-carregando.png) |
| Abrindo com cópia | a tela com os últimos valores e "Valores de 28/12, vistos ontem às 09:12. Atualizando…" | |
| Servidor acordando, sem cópia há 5 s | "Ligando o servidor", barra de 0 a 60 s; abre sozinho | |
| Erro: 75 s, sem rede ou 5xx | o que falhou, que os dados estão salvos e "Tentar de novo" | [tela inteira](mockups/v5/final/inicio-erro.png) |
| Uma parte falhou | o resto continua. Faixa junto do total: "O total não conta com os seus fundos, que não carregaram agora." O bloco da classe fica cinza, com "Tentar de novo" ao lado. Com 503: "Fundos ainda não estão disponíveis", sem o botão | [Carteira](mockups/v5/final/carteira-erro.png) |
| Papel sem preço | o papel aparece com o aplicado e "Sem preço", "fora do total"; uma faixa diz quanto ficou de fora | [Início](mockups/v5/final/inicio-sem-preco.png) · [Carteira](mockups/v5/final/carteira-sem-preco.png) |
| Valores ocultos | `R$ ••••`; gráficos em porcentagem | [Início](mockups/v5/final/inicio-oculto.png) · [Carteira](mockups/v5/final/carteira-oculto.png) |
| Dado atrasado | faixa de atenção: "Preços parados em 23/12, 2 pregões atrás. O valor pode ter mudado." | |
| Sem previsão do ativo | "A faixa deste ativo ainda não foi calculada." | |
| Vazio | o que é, por que está vazio e uma ação | |
| Arquivo recusado | motivo exato e "Escolher outro arquivo" | |
| Sessão vencida | volta ao login com aviso e retorna à mesma página | |
| Página inexistente | "Não encontramos esta página" e a busca | |

Os estados com link existem também em celular (`-celular`).

**Cópia no aparelho** (Início e Carteira): última resposta boa, separada por pessoa, só com sessão ativa; vence em 30 dias; apagada ao sair ou apagar a conta. Sem CPF, conta, token ou arquivo. Com valores ocultos, já abre oculta. Nada é gravado só no aparelho.

**Avisos rápidos** só confirmam o que terminou, com "Desfazer" quando existir. Somem em 6 s e pausam com ponteiro ou foco. Erro nunca vai neles.

## 10. Textos

Português do Brasil, frase curta, "você". Botão começa com verbo e diz o resultado. Sem travessão, exclamação, caixa alta ou "ops".

### Data dos valores

| Situação | Texto |
|---|---|
| **Site público, sempre** | "+R$ 106,48 no último pregão" e "Bolsa no fechamento de ontem, 29/12. Renda fixa e fundos: valores de 28 e 29/12." |
| Depois de fim de semana | "Bolsa no fechamento de sexta, 08/01." |
| Rodando no próprio computador, pregão aberto | "+R$ 106,48 hoje" e "Bolsa às 14:05, com cerca de 15 min de atraso." |
| Celular | "Bolsa no fechamento de 29/12. Resto: 28 e 29/12." |
| Carteira nova, mês em andamento | "Dezembro vai até hoje." |

Nunca "ao vivo" nem "tempo real". Horário de Brasília, sem escrever o fuso. "Hoje" e "ontem" sempre com a data.

### Vocabulário

| Técnico | Na tela | Ajuda (`?`) |
|---|---|---|
| Aporte | O que você colocou | |
| Rentabilidade | Rendeu; Resultado | "Resultado: valor de hoje menos o que você aplicou. Rendeu: inclui os proventos." |
| Volatilidade | Oscilação: baixa, média, alta, muito alta | "Quanto o preço costuma variar." |
| Intervalo de previsão | Faixa provável | "Onde o preço deve estar no fim do prazo, em 8 de cada 10 casos, segundo nosso modelo." Em ações, no prazo de 3 meses: "Nos testes com o passado, terminou dentro dela em cerca de 3 de cada 4 vezes." |
| Data-com | Para receber, ter até | "Quem tem o ativo no fim deste dia recebe o provento." |
| Drawdown · Beta | Maior queda · Se o Ibovespa cair 10% | "Do ponto mais alto ao mais baixo no período." |
| Ordem a mercado · limitada | Preço do momento · Definir um limite | |
| Benchmark | CDI, Ibovespa | "CDI é a referência da renda fixa." |
| JCP | JCP | "Juros sobre capital próprio: outra forma de a empresa dividir o lucro. Já sem o imposto." |
| Come-cotas | Imposto adiantado (come-cotas) | "Imposto que o fundo desconta em maio e novembro." |
| Fato relevante | Fato relevante | "Aviso oficial que a empresa é obrigada a publicar quando algo pode afetar o preço." |
| DARF | guia de pagamento (DARF) | "Documento usado para pagar imposto federal." |

### Frases que não mudam

| Situação | Texto |
|---|---|
| Papel sem taxa | Conta pelo valor aplicado até você informar a taxa. |
| Papel sem preço | BOVA11 ainda não tem preço. Os R$ 2.635,60 que você aplicou estão fora do total. |
| Fundo sem projeção | Os fundos não têm projeção e entram com o valor de hoje. |
| Ativo não reconhecido | Não reconhecemos o código ELET3. Se deixar para depois, importamos o resto e perguntamos de novo no Início. |
| Diferença com a B3 | ITUB4: calculamos 180, a B3 informa 200. Pode faltar uma compra antiga, uma bonificação ou uma transferência entre corretoras. |
| Execução parecida com a da B3 | É o mesmo negócio de 29/12? Se for, ele não entra de novo. |
| Arquivo errado | Não reconhecemos "{nome}". Envie a planilha .xlsx da B3 ou o extrato de fundos do Inter em PDF. |
| Nada novo | Tudo deste arquivo já está na sua carteira. |
| Envio pronto | Carteira atualizada. 34 lançamentos importados. |
| Login inválido | E-mail ou senha inválidos. Confira os dois e tente de novo. |
| Cadastro | Se este e-mail for novo, enviamos um link para {e-mail}. Ele vale por 24 horas. |
| Falha ao salvar | Não sabemos se foi salvo. Toque em Conferir. Se já estiver salvo, não lançamos de novo. |
| Limite de vendas | Regra geral: até R$ 20 mil vendidos em ações no mês, o ganho com ações é isento. Conta o total vendido, não o lucro. ETFs, BDRs e FIIs não têm essa isenção. |
| Ferramenta oficial | O Investclaro não calcula o imposto. O ReVar, da Receita, é gratuito, faz a conta e emite a guia de pagamento (DARF). |

## 11. Acessibilidade

Alvo: WCAG 2.2 AA.

| Texto ou elemento / fundo | Claro | Escuro |
|---|---:|---:|
| `text` / `bg` · `surface-2` | 11,7 · 10,1 | 15,4 · 11,9 |
| `text-2` / `bg` · `surface-2` · `unread` | 6,5 · 5,6 · 5,9 | 8,9 · 6,9 · 6,8 |
| `up` / `bg` · `surface-2` | 6,5 · 5,7 | 9,3 · 7,2 |
| `down` / `bg` · `surface-2` | 6,2 · 5,4 | 8,4 · 6,5 |
| `on-primary` / `primary` | 11,7 | 6,6 |
| texto sobre `sun` | 6,6 | 6,6 |
| texto sobre as classes: menor valor (Ações) | 4,7 | 4,7 |
| `border-strong`, `line-2`, `range-edge` / `bg`: menor | 3,8 | 4,8 |

`border` fica abaixo de 3:1 de propósito: é divisória, nunca o limite de um controle.

- **Toque:** 44 × 44 px.
- **Estrutura:** um `h1` por tela. No Início e na Carteira, é o nome da carteira com o total; o resto é `h2`. Tabela agrupada é uma tabela só, com `rowheader` no papel e a classe como `rowgroup` com nome. "Ir para o conteúdo" é o primeiro Tab.
- **Ordem do HTML = ordem do celular.** A grade só reposiciona no computador.
- **Teclado:** `/` foca a busca; ↓ ↑ andam em listas de escolha; ← → em opções e no gráfico; `Esc` fecha sino, ficha e menu e devolve o foco.
- **Leitor de tela:** "alta de 1,12%"; "valor oculto"; o gráfico tem frase com começo, hoje e faixa; códigos com `translate="no"`.
- `role="status"` para carregando e salvo; `role="alert"` só para erro. Erro de campo ligado por `aria-describedby`, com foco no primeiro.

**Verificado nos protótipos em 30/12/2026:** axe-core, regras A e AA, nas 58 telas e nos dois temas, sem falhas. **Não testado:** leitor de tela, zoom de 200% e pessoas reais.

## 12. Dados

Contratos: [patrimônio e avisos](../fases/2026-12-30-patrimonio-e-avisos.md), renda fixa, fundos e preço atual (`docs/fases/` e ADRs 0014 e 0015), e o [OpenAPI](../../web/openapi/openapi.json).

| Tela | Rotas |
|---|---|
| Início | `/wealth`, `/summary`, `/income`, `/fixed-income`, `/notifications`, `/orders`, `/quotes` só fora do site público |
| Carteira | `/wealth` (blocos), `/summary` (bolsa), `/fixed-income`, `/funds` (linhas) |
| Abas | `/performance`, `/income`, `/risk`, `/sales-tax`. Desempenho e Risco medem só a bolsa: enquanto for assim, o título diz "Sua bolsa em 2026" e "Risco da sua bolsa" |
| Enviar | `/imports/preview`, `/imports`, resposta do fundo, correção do papel |

O site calcula: peso no total, `rendeu = result + income`, "o que você colocou" mês a mês (aplicado de hoje menos os aportes posteriores) e a porcentagem do dia sobre o total.

| Falta na API | Sem isso |
|---|---|
| Se a taxa é calculada ou informada, em cada papel | não dizer "calculada" |
| `asset_class`, `symbol` e data do evento em `/notifications` | quadradinho neutro com o tipo |
| Rendimento dos mesmos depósitos a 100% do CDI, em reais | a frase do CDI some |
| Valor estimado no vencimento | mostrar o valor atual, com a data |
| Se `income` já vem sem imposto | conferir antes de ligar: a conta usa o que caiu na conta |
| Manchetes em `/notifications`, com o nome do jornal | o grupo "Nos jornais" some |

## 13. Pronto quando

- As telas batem com os mockups nos dois temas, em 1440, 1280 e 390 px, sem rolagem lateral em 320.
- Só tokens: nenhuma cor escrita em componente. Todos os estados da seção 9 existem.
- axe sem falhas A e AA; as tarefas principais feitas só com teclado.
- A conta do ano fecha no centavo e bate com as barras. Simulado e real nunca somam.
- Nenhum texto recomenda operação; nenhum número sem data.
- Quem não conhece o app diz, em poucos segundos, quanto tem, o que mudou e o que precisa fazer.
