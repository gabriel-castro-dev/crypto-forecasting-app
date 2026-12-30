# Investclaro v5: visual final

30/12/2026 · **Aguarda o sim do mantenedor.** Até lá vale o [Design.md](Design.md) (v4). Junta o que foi escolhido nas [três direções](2026-12-30-direcoes-v5.md). Números inventados.

| Tela | Claro | Outras |
|---|---|---|
| Início | [computador](mockups/v5/final/inicio.png) · [celular](mockups/v5/final/inicio-celular.png) | [sino aberto](mockups/v5/final/inicio-sino.png) · [escuro](mockups/v5/final/inicio-escuro.png) · [carteira pequena](mockups/v5/final/inicio-pequena.png) · [lateral petróleo](mockups/v5/final/inicio-lateral-petroleo.png) |
| Carteira | [computador](mockups/v5/final/carteira.png) · [celular](mockups/v5/final/carteira-celular.png) | [detalhe aberto](mockups/v5/final/carteira-detalhe.png) · [escuro](mockups/v5/final/carteira-escuro.png) · [carteira pequena](mockups/v5/final/carteira-pequena.png) |

Protótipo navegável: [`prototypes/v5/final/inicio.html`](prototypes/v5/final/inicio.html). O sino abre, o bloco filtra a lista e o papel abre o detalhe.

## Regras que amarram tudo

- **Uma letra:** Gabarito. **Três raios:** 14 no bloco grande, 10 no botão e no quadradinho, 6 na etiqueta.
- **Uma cor por classe**, em blocos, quadradinhos, etiquetas e avisos. Muda só o tom entre claro e escuro.
- **Amarelo da marca** é menu, mês atual, linha selecionada e "na carteira hoje".
- **O quadradinho diz algo:** a data, se há data; senão, o código do papel. Nunca só um ícone.
- **Verde e vermelho** só em ganho e perda, sempre com sinal.

| Classe | Claro | Escuro |
|---|---|---|
| Renda fixa | `#0F3D4C` | `#2F6F86` |
| Ações | `#F4866A` | `#F4866A` |
| FIIs | `#93D6BF` | `#9FE0CA` |
| Fundos | `#28789A` | `#55A9D6` |
| ETFs | `#B9A8F0` | `#C9BBF4` |
| BDRs | `#FFE79A` | `#FFDF85` |

O lilás e o amarelo claro mudaram um pouco em relação à direção C, para passar no teste de daltonismo: pior par com diferença 10,4 no claro e 8,5 no escuro (mínimo 8). Em visão comum, 15,4 e 13,8; no escuro fica abaixo da meta de 15, por isso todo bloco leva o nome da classe. Texto sobre as cores: 4,7:1 ou mais.

## Decisões

1. **Ordem do Início:** quanto tenho e por que mudou; o que precisa de mim; como rendeu; para onde pode ir; detalhes do dia e do que vai entrar; a conta do ano fecha a tela.
2. **O bloco da Carteira é o subtotal da classe.** Ele fica alinhado às linhas dela, então a lista não repete o total. Sobra uma linha de total, no fim.
3. **Sino e "Para ver agora":** no sino, o que já está em "Para ver agora" aparece só pelo título. O texto inteiro fica para as novidades.
4. **Carteira pequena:** com menos de dois papéis de bolsa, "O que mexeu" some, porque a frase do topo já diz tudo. "Vai cair na conta" sobe e o gráfico cresce. Meses antes do começo ficam vazios, com a frase "Sua carteira começou em março".
5. **Detalhe do papel:** ao lado da lista em tela larga; até 1360 px, por cima dela.
6. **Barra lateral amarela no claro**, minha preferência: é o que mais distingue o app, e o petróleo já é a cor da renda fixa. **No escuro ela é petróleo**, porque o amarelo cheio ofusca.
7. **Preço:** "Bolsa às 14:05, com cerca de 15 min de atraso" ou "Bolsa no fechamento de ontem, 29/12". No segundo caso, "hoje" vira "no último pregão" e a coluna leva a data.

## Contas

- **Rendeu** = `result + income` do mês. As barras somam o mesmo valor da conta do ano.
- **Conta do ano** = começo + colocou + rendeu − proventos = hoje. Começo zero e proventos zero somem.
- **Projeção:** variação em reais (`lower_change`, `upper_change`), com `covered_pct` no texto.

## O que falta na API

| Peça | Falta | Se não vier |
|---|---|---|
| Quadradinho dos avisos | `asset_class`, `symbol` e a data do evento em `/notifications` (hoje `symbol` pode vir nulo) | o site cruza com as posições, ou usa um quadradinho neutro com o tipo |
| Frase do CDI em reais | rendimento dos mesmos depósitos a 100% do CDI. `/summary` só dá a porcentagem, e só da bolsa | a frase some |
| "Cerca de R$ 8.690 voltam" | valor estimado no vencimento, por papel | mostrar o valor atual, com a data |
| Proventos na conta do ano | confirmar se `income` é líquido de imposto. O que caiu na conta é o líquido | conferir antes de ligar |
| Meses antes da carteira | como `/wealth` devolve meses sem nada | o site trata valor e aporte zerados como mês vazio |

O site calcula: o peso de cada papel no total (o de `/summary` é só da bolsa), a variação do dia com `/quotes` e a porcentagem do dia sobre o total. "Falta a taxa" vem de `incomplete`, não dos avisos.

## Ainda sem desenho

Vazio, carregando, erro, classe indisponível, papel sem preço, valores ocultos, detalhe no celular e as outras abas da Carteira.
