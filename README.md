<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/design/brand/horizontal-escuro.svg">
    <img src="docs/design/brand/horizontal-claro.svg" alt="Investclaro" width="340">
  </picture>
</p>

<p align="center">Veja o que você tem, o que mudou e o que pode acontecer com seus investimentos.</p>

<p align="center"><a href="https://crypto-forecasting-app.vercel.app"><b>Abrir o Investclaro</b></a></p>

O **Investclaro** junta em uma tela só o que você tem na bolsa, em renda fixa e em fundos. É para quem investe pensando em anos, não em minutos. É gratuito, de código aberto e não comercial.

![Tela Início: valor da carteira, quanto rendeu em cada mês, a conta do ano e a faixa provável em 3 meses](docs/design/mockups/v5/final/inicio.png)

<table>
  <tr>
    <th>Carteira</th>
    <th>Notícias</th>
    <th>No celular</th>
  </tr>
  <tr>
    <td width="40%" valign="top"><img src="docs/design/mockups/v5/final/carteira.png" alt="Tela Carteira, com um bloco de cor para cada tipo de investimento"></td>
    <td width="40%" valign="top"><img src="docs/design/mockups/v5/noticias/noticias.png" alt="Tela Notícias, com o resumo do pregão e as manchetes por assunto"></td>
    <td width="20%" valign="top"><img src="docs/design/mockups/v5/final/carteira-detalhe-celular.png" alt="Ficha de um investimento no celular"></td>
  </tr>
</table>

<sub>Imagens do desenho aprovado, com nomes, valores e manchetes inventados. No site, "Mudanças" agora fica dentro de "Notícias".</sub>

## O que ele faz

- **Tudo em um total:** ações, FIIs, ETFs, BDRs, CDB, LCI, LCA, Tesouro e fundos de investimento.
- **Quanto rendeu:** mês a mês, com proventos, e comparado ao CDI. O desempenho da bolsa também é comparado ao Ibovespa.
- **O que vem por aí:** proventos anunciados e vencimentos da renda fixa.
- **Para onde pode ir:** uma faixa provável, nunca um valor certo. O placar conta quantas faixas dos ativos acertaram e quantas erraram. É estimativa, não promessa.
- **Avisos no sino:** só o que afeta a sua carteira, como um vencimento próximo ou um provento.
- **Notícias por assunto:** resumo do pregão, dividendos, economia, mundo e mudanças de impostos, sempre com o link da fonte.
- **Vendas do mês:** quanto você já vendeu e o que isso muda no imposto.
- **Ordens de treino:** simule com dinheiro fictício ou prepare os dados para digitar na corretora.

Cripto é o segundo modo: por enquanto, tem preços, previsões e simulação.

## Como usar

1. Abra [crypto-forecasting-app.vercel.app](https://crypto-forecasting-app.vercel.app), crie a conta e confirme o e-mail. O servidor gratuito dorme quando ninguém usa: a primeira abertura pode levar cerca de um minuto.
2. Baixe os arquivos. Os dois primeiros ficam na [Área do Investidor da B3](https://www.investidor.b3.com.br/):

   | Arquivo | O que traz | Onde baixar |
   |---|---|---|
   | **Movimentação** (Excel) | a história: compras, vendas e proventos | Extratos > aba Movimentação > Filtrar o **maior período** > baixar em Excel |
   | **Posição** (Excel) | valor e vencimento da renda fixa | Minha carteira > Visão geral > botão "Ir para posição", no fim da página > baixar em Excel |
   | **Extrato de fundos** (PDF) | os fundos de investimento, que a B3 não mostra | no Banco Inter, extrato de movimentação de fundos, no maior período |

3. Em **Carteira > Enviar arquivos**, envie os três juntos. Se não tem um deles, envie os outros e complete depois.
4. Confira o que foi lido e salve. Se faltar a taxa de algum papel, o app pergunta.

> **Escolha sempre o maior período.** Uma planilha de um mês só não mostra o que você comprou antes, e esses papéis ficam sem o valor aplicado.

Não quer enviar arquivo? Dá para lançar tudo à mão.

## O que ele não faz

- **Não recomenda** comprar nem vender. O app informa, e a decisão é sua.
- **Não envia ordem real.** Quem executa é você, na sua corretora.
- **Não mostra o preço de agora da B3.** O preço é o do pregão anterior.
- **Não lê fundos de qualquer banco.** Por enquanto, só o PDF do Banco Inter.
- **Não calcula o imposto a pagar.** Para isso, aponta a ferramenta gratuita da Receita.

## Seus dados

Os arquivos são lidos e descartados. CPF, nome e número de conta não são guardados. Nenhuma outra conta acessa a sua carteira. Em **Perfil**, você pode baixar tudo o que está guardado ou apagar a conta com todos os dados.

## Participar

Achou um problema ou tem uma ideia? [Abra uma issue](https://github.com/gabriel-castro-dev/crypto-forecasting-app/issues/new/choose), sem precisar programar. A página é pública: não envie senha, CPF nem extrato.

| Quero | Leia |
|---|---|
| ajudar, com ou sem código | [CONTRIBUTING.md](CONTRIBUTING.md) |
| achar o arquivo certo para mudar algo | [ONDE-MEXER.md](ONDE-MEXER.md) |
| entender a API e as coletas | [server/README.md](server/README.md) |
| entender o site | [web/README.md](web/README.md) |
| saber o que vem depois | [docs/ROADMAP.md](docs/ROADMAP.md) |

## Como é feito

[![CI](https://github.com/gabriel-castro-dev/crypto-forecasting-app/actions/workflows/ci.yml/badge.svg)](https://github.com/gabriel-castro-dev/crypto-forecasting-app/actions/workflows/ci.yml)

| Parte | Tecnologia | Onde roda |
|---|---|---|
| Site | Nuxt 4, Vue 3, Tailwind | Vercel |
| API | Python, FastAPI | Render |
| Coletas e modelos | Python, scikit-learn, LightGBM, CatBoost | GitHub Actions |
| Banco e login | PostgreSQL | Supabase |
| Preferências | Firestore | Firebase |

Os dados vêm de fontes públicas e gratuitas: Yahoo Finance, B3, CVM, FNET, Banco Central, brapi, Binance e jornais por RSS.

Licença [MIT](LICENSE).
