# Fase 9 — Notícias, sentimento e "por que mexeu?"

ADRs: 0006, 0007, **0013** · Etapas: plano, **design**, back-end, front-end, fechamento · Depende das Fases 1 e 2

## Objetivo

Mostrar, na página do ativo, as notícias e os documentos oficiais que saíram sobre ele, o tom desses textos quando houver volume para isso, e o que saiu perto de uma variação forte. Tudo com fonte e link.

**Fora deste plano:** alertas e diário de decisões. Eles dependem da carteira (Fase 3) e ganham plano próprio. Sentimento **não** entra na previsão.

## O que a pesquisa mudou

1. **O gargalo é a cobertura, não o modelo.** Em 24 horas, 367 manchetes de 10 veículos citaram o código de apenas 20 ativos, e só 2 deles tiveram 5 textos ou mais. Quase todo ativo vai mostrar "dados insuficientes" no sentimento.
2. **Os modelos prontos em português foram fracos no teste:** 19 acertos em 30 manchetes. Responder sempre "negativo" acertaria 15.
3. **Vários veículos com RSS restringem o uso.** Entram só as fontes sem proibição encontrada.

Por isso a ordem é: **primeiro notícias e documentos, que já são úteis sozinhos; o sentimento só aparece se passar no teste.**

## 1. Fontes

Testadas em 30/12/2026, por volta de 00h50 de Brasília, de rede residencial, sem conta. **Falta repetir no GitHub Actions** (entrega 0). É uma medição de um dia, em semana de festas.

### Entram

| Fonte | Volume medido | Atraso | Cobertura e regra de uso |
|---|---|---|---|
| [Plantão de Notícias da B3](https://sistemasweb.b3.com.br/PlantaoNoticias/Noticias/Index?agencia=18) (JSON do próprio site) | 28/12: 1.338 avisos, 42 com "Fato Relevante". 29/12: 862 e 38 | mesmo dia, com hora | Traz a raiz do código (`TEND`, `HGBS`) e cobre FII. A maior parte são CRIs, que devem ser descartados. Consulta de até 30 dias. Os [termos](https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso/) vedam uso comercial e redistribuição de dados de mercado; não achamos cláusula sobre robôs. Rota não documentada, pode mudar |
| [CVM, documentos IPE](https://dados.cvm.gov.br/dataset/cia_aberta-doc-ipe) | 2.566 fatos relevantes e 5.772 comunicados em 2026 | **até 7 dias**: o arquivo é semanal | Dado aberto (ODbL), com link do documento. Serve para conferir e completar a B3, não para o dia. Não cobre FII |
| [InfoMoney](https://www.infomoney.com.br/feed/) (RSS) | 116 por dia | minutos | 8 manchetes com código. Não achamos os termos de uso; o `robots.txt` permite. O feed mostra 10 itens, cerca de meia hora, mas aceita `?paged=N` |
| [Valor](https://pox.globo.com/rss/valor) e [Valor Investe](https://pox.globo.com/rss/valorinveste) (RSS) | 100 ou mais, e 9 | minutos | Quase nunca citam o código; exigem busca pelo nome. Não achamos os termos sobre RSS |
| [Agência Brasil, economia](https://agenciabrasil.ebc.com.br/rss/economia/feed.xml) (RSS) | 6 por dia | horas | Só economia geral. [Autoriza reprodução jornalística](https://agenciabrasil.ebc.com.br/sobre) com crédito |

Procurando também pelo nome da empresa, com uma lista rápida de 30 nomes, essas fontes de RSS ligaram 30 textos a 13 empresas. Com Money Times, Suno e Seu Dinheiro seriam 68 textos e 27 empresas.

### Dependem de decisão do mantenedor

| Fonte | Por dia | Situação |
|---|---|---|
| [Suno](https://www.suno.com.br/noticias/feed/) | 23, sendo 14 com código | Melhor cobertura por ativo, mas os [termos](https://www.suno.com.br/termos-de-uso/v4/) vedam reproduzir "no todo ou em parte" |
| [Money Times](https://www.moneytimes.com.br/feed/) | 39, sendo 7 com código | [Mesma restrição](https://www.moneytimes.com.br/termos-de-uso/) |
| [Seu Dinheiro](https://www.seudinheiro.com/feed/) | 14, sendo 2 com código | [Mesma restrição](https://www.seudinheiro.com/termos-de-uso) |

**Recomendação:** ficam fora até os veículos responderem a um e-mail pedindo permissão para exibir manchete, crédito e link em um app gratuito. Cada fonte é uma linha de configuração, então ligar depois é simples.

### Ficam fora

| Fonte | Motivo |
|---|---|
| Google News RSS | Foi a de maior volume (52 itens de PETR4 em 17 h), mas o próprio feed proíbe uso fora de leitor pessoal, e o `robots.txt` não libera `/rss` |
| [Exame](https://exame.com/termos-de-uso/) | Proíbe coleta automatizada |
| [Investing](https://br.investing.com/about-us/terms-and-conditions) | Proíbe armazenar e exibir |
| [Cointelegraph](https://cointelegraph.com.br/terms-and-privacy) e [Livecoins](https://livecoins.com.br/termos-de-uso/) | O primeiro proíbe coleta automatizada; o segundo, guardar em banco de dados |
| GDELT | A API recusou as três tentativas (HTTP 429), inclusive a primeira. Os arquivos brutos respondem, mas são cerca de 5 MB a cada 15 minutos |
| [Serper](https://costbench.com/software/web-scraping/serper/free-plan/) | 2.500 buscas grátis **uma única vez**, segundo terceiros; depois, pacote de US$ 50 com validade de 6 meses. Consultar 150 ativos por dia gasta tudo em 17 dias. Pede conta |
| Bluesky | A busca responde sem conta em `api.bsky.app` (`public.api.bsky.app` deu 403). Em português: Ibovespa 12 por dia, bitcoin 26, VALE3 menos de 1, WEGE3 1 a cada 4 ou 5 dias. PETR4, sem filtro de idioma, 2 por dia, com muito robô repetindo manchete. Pouco para medir opinião |
| Folha, G1, Brazil Journal, Portal do Bitcoin | Funcionam, mas não trouxeram código de ativo da B3 no dia. Termos não conferidos |
| E-Investidor e CNN Brasil | Feed parado há 7 meses e feed inexistente (404) |

**Cripto:** sem os portais especializados, sobram as manchetes de Bitcoin dos veículos gerais. Começa só com notícias, sem sentimento. Conferir os termos do Portal do Bitcoin antes de ligar.

**O que guardamos:** manchete, link, data e fonte. Nunca resumo, corpo, imagem ou nome de autor. O job nunca abre o link da notícia.

## 2. X e Reddit

**X: não usar.** Não existe caminho gratuito viável.

- **API oficial:** paga por uso, [US$ 0,005 por post lido](https://docs.x.com/x-api/getting-started/pricing.md), sem plano grátis para novos projetos. Ler 100 posts por dia de 20 ativos custaria cerca de US$ 300 por mês.
- **Bibliotecas não oficiais** (`twikit`, `twscrape`): usam login de uma conta real, imitam o navegador para passar pela proteção do site e [quebram quando o X muda](https://github.com/d60/twikit/issues/408). O X [proíbe coleta sem autorização](https://techcrunch.com/2023/09/08/x-updates-its-terms-to-ban-crawling-and-scraping), e bloqueio de conta e de IP é um risco relatado pelos próprios projetos. Só existe opção que viola os termos e contorna bloqueio, então a resposta é não.

**Reddit: fora, confirmado.** Pedidos novos de acesso acabaram em 31/10/2026, o RSS em 13/11/2026, e a API pública fecha para todos em março de 2027 ([PPC Land](https://ppc.land/reddit-to-halt-public-data-api-access-in-march-2027-as-14-000-apps-register/), [Decrypt](https://decrypt.co/379892/reddit-killing-rss-feeds-public-api-access-ai-scrapers)). No teste, a leitura sem conta deu 403 e o RSS, 404.

## 3. Classificação

### O que dizem os estudos

- Em finanças, um estudo brasileiro de 2025 mostra o Gemini 2.0 Flash com 79% de acerto em manchetes, contra 48% a 64% dos demais ([arXiv 2510.15929](https://arxiv.org/abs/2510.15929)). Os textos usados estavam **em inglês**.
- Em português, fora de finanças, 23 modelos foram comparados em 12 bases: os maiores passaram de 92%, e alguns de 7 a 13 bilhões de parâmetros, de 90% ([JBCS 2025](https://journals-sol.sbc.org.br/index.php/jbcs/article/view/5793)).
- O FinBERT-PT-BR declara 76% de acerto ([BWAIF 2023](https://sol.sbc.org.br/index.php/bwaif/article/download/24960/24781)). Uma [versão reajustada por terceiros](https://huggingface.co/lucasalmda/pt-br-financial-sentimental-analysis) mediu 34% no modelo original e 78% na sua, com 125 textos.
- **Não achamos** comparação direta entre FinBERT-PT-BR e IA generativa em notícias financeiras brasileiras.

### Prova pequena (30/12/2026)

30 manchetes reais, rotuladas **por um agente de IA** antes de rodar os modelos: 15 negativas, 8 neutras e 7 positivas. Serve para achar problemas, não para escolher.

| Modelo | Acertos | F1 macro | F1 positivo / negativo / neutro |
|---|---|---|---|
| FinBERT-PT-BR | 19 de 30 | 0,56 | 0,36 / 0,80 / 0,53 |
| Versão reajustada (média de 3 modelos) | 19 de 30 | 0,54 | 0,25 / 0,81 / 0,56 |
| Sempre "negativo" | 15 de 30 | 0,22 | 0 / 0,67 / 0 |

Tempo na CPU: 1 segundo para as 30 manchetes. O arquivo do FinBERT tem 436 MB.

- **Acerta** queda explícita: "Magazine Luiza (MGLU3) tomba 19,76%…".
- **Perde positivos:** "Bitcoin hoje: BTC sobe para US$ 48 mil…" saiu negativo; "CSN Mineração paga dividendos…", neutro.
- **Confia demais em palavra solta:** "Dólar fecha em queda de 0,03%" saiu negativo com 93%.
- Com confiança de 80% ou mais, acertou 12 de 14. Vale testar esse corte, que aumenta os casos de "dados insuficientes".

A IA por API **não foi testada**: exigiria chave.

### Recomendação

**Modelo local no GitHub Actions como padrão. IA por API só se ganhar com folga e se mostrar estável.**

- As cotas mudam: o OpenRouter grátis dá [50 chamadas por dia](https://openrouter.ai/docs/api/reference/limits.md), e o OpenCode Zen oferece modelos ["por tempo limitado"](https://opencode.ai/docs/zen/).
- Já aconteceu aqui: em 30/12/2026 os dois modelos do Zen em `server/config.py` (`deepseek-v4-flash-free` e `nemotron-3-ultra-free`) **não estão mais na lista pública do serviço**. A leitura do dia deve depender só do OpenRouter. Corrigir fora desta fase.
- Um modelo fixo dá o mesmo resultado para o mesmo texto e não obedece a instruções escondidas nele.

### Comparação com 300 textos

1. **Amostra:** 200 manchetes da B3 ligadas a um ativo, 60 de mercado e 40 de cripto, de pelo menos 4 semanas, sem repetir a mesma história.
2. **Pergunta única ao rotular:** "para quem tem este ativo, a manchete é boa, ruim ou neutra?" Dúvida é neutra.
3. **Rótulos do mantenedor**, sem ver a resposta dos modelos. Ele repete 60 uma semana depois; se concordar consigo mesmo em menos de 80%, o critério é refeito.
4. **Divisão:** 100 para ajustar corte e instrução, 200 para o resultado, abertos uma única vez.
5. **Candidatos:** sempre a classe mais comum, FinBERT-PT-BR, versão reajustada e uma IA gratuita em lotes de 20 (15 chamadas).
6. **Medidas:** F1 macro com intervalo por reamostragem, acerto por classe e inversões entre positivo e negativo.

| Regra | Valor proposto, a fixar antes de abrir os 200 |
|---|---|
| Publicar sentimento | F1 macro de 0,70 ou mais e no máximo 5% de inversões |
| Trocar o local pela IA | ganho de 0,05 ou mais, com intervalo acima de zero, e 14 dias seguidos sem falha que deixe textos sem resposta |
| Ninguém passa | publica só notícias; o sentimento não aparece |

As manchetes rotuladas não entram no git, conforme o ADR-0006. Ficam o critério, os totais e o resultado, em `docs/ml/experiments.md`.

## 4. Quando rodar

**O horário do GitHub não é confiável.** Medido neste repositório, o job diário marcado para 00:05 UTC, em 26 execuções (25 em outubro e 1 em 29/12/2026), começou **de 3h47 a 6h50 depois, com mediana de 4h25**. Na coleta da B3 de 29/12, de dois horários marcados só apareceu uma execução, às 02:09 UTC. O [GitHub avisa](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) que atrasa em carga alta, principalmente na hora cheia, e pode descartar execuções.

A ideia do mantenedor está certa, desde que os horários sejam adiantados e nenhum dependa do outro:

| Objetivo | Cron (UTC) | Brasília | Chegada, com o atraso medido |
|---|---|---|---|
| Antes da abertura | `23 5 * * *` | 02:23 | 06:10 a 09:13 |
| Depois do fechamento | `23 20 * * *` | 17:23 | 21:10 a 00:13 |
| Por volta das 20h, como reserva | `23 23 * * *` | 20:23 | 00:10 a 03:13 |

- O atraso foi medido de madrugada; à noite pode ser outro. Rever após 30 dias, com os horários gravados em `ingestion_runs`.
- **As três execuções são iguais:** cada uma busca as últimas 48 horas e ignora o que já existe. Perder uma só atrasa, desde que outra rode dentro desse prazo.
- A tela mostra "atualizado às 21h40", nunca promete horário.
- O fechamento da B3 só chega na manhã seguinte (`b3-daily`). Portanto **"por que mexeu?" aparece no dia seguinte ao pregão**, mesmo com a notícia já coletada.

Um agendador externo seria pontual, mas guardaria uma credencial do repositório em um terceiro. Não compensa para dado diário.

## 5. Outro repositório ou este?

**Recomendação: job neste repositório, com workflow próprio.** A separação que importa já existe: a coleta não roda na API, tem imagem, horário e secrets dela, e uma falha não derruba o site.

| | Este repositório | Outro repositório |
|---|---|---|
| Ativos, migrations, `ingestion_runs`, testes | reaproveita | duplica ou publica como pacote |
| Mudança de tabela | um PR | dois PRs, em ordem |
| Chave de escrita do Supabase | um lugar | dois lugares |
| Agendamento desligado após 60 dias sem atividade | um para vigiar | dois |
| Isolamento de falha | igual | igual |
| Linguagem | Python, que o FinBERT já exige | livre |

Go ou TypeScript não ajudam aqui: são poucas centenas de textos por execução, e a espera é de rede. O que daria razão ao mantenedor no futuro: coleta contínua (de minuto em minuto), outro produto usando os mesmos dados ou outra pessoa cuidando do coletor. Para deixar essa porta aberta, o código fica em `server/app/news/` e só conversa com o resto pelas tabelas.

## 6. Como mostrar sem enganar

| Situação | Texto na tela |
|---|---|
| Sentimento do ativo com volume | "Mais negativas que positivas: 7 de 12 textos, de 4 fontes, em 7 dias" |
| Sem volume | "Dados insuficientes: 2 textos em 7 dias", com os textos listados |
| Sem nada | "Nenhuma notícia encontrada nas fontes que acompanhamos" |
| Variação com notícia próxima | "PETR4 caiu 3,1% em 29/12. O Ibovespa caiu 0,4%. Saíram nesse período:" e a lista |
| Variação sem notícia | "Não encontramos notícia ou documento que explique esta variação" |

- **Mínimos propostos:** ativo, 5 textos de 3 fontes em 7 dias; mercado, 20 textos de 3 fontes em 24 horas. Com só InfoMoney, Valor, Valor Investe e Agência Brasil, poucos ativos passam. Rever após 30 dias.
- **Mostrar contagem, não nota de 0 a 100**, que sugere uma precisão inexistente.
- **"Humor do mercado" e "tom das notícias do ativo" são blocos separados.** O primeiro nunca substitui o segundo quando faltam textos. A palavra é "tom das notícias": não medimos o que os investidores pensam.
- **Manchete com dois ou mais ativos** aparece na lista de todos, mas não conta no tom de nenhum: "Ibovespa sobe com Petrobras; Magalu despenca" tem dois sentidos.
- **Fato relevante** aparece como documento e não recebe sentimento: o título não diz o assunto.
- **Nunca escrever "caiu por causa de".** A lista mostra proximidade no tempo, não causa.
- O tom não usa verde e vermelho como única pista, não vira sinal e não aparece ao lado do botão de ordem.

"Por que mexeu?" aparece quando o retorno do ativo menos o do Ibovespa passa de 2 desvios-padrão das últimas 60 sessões. A diferença também precisa passar de 1 ponto percentual. A janela vai do fechamento da sessão anterior ao fechamento da sessão. **Não usa IA:** é consulta ao banco com frase fixa.

## Banco

| Tabela | Conteúdo | Chave |
|---|---|---|
| `news_items` | `source`, `kind` (`news`, `filing`), `filing_type`, `time_known`, `title` (até 300 caracteres), `url`, `published_at`, `fetched_at`, `market` | `id`; `url` única |
| `news_item_assets` | mercado, símbolo e como a ligação foi feita (`symbol`, `root`, `cnpj`, `name`) | `(news_item_id, market, symbol)` |
| `news_sources` | última coleta concluída e falhas seguidas de cada fonte | `source` |
| `news_sentiment` | rótulo, confiança, `model_version`, `created_at` | `(news_item_id, model_version)` |
| `sentiment_daily` | por dia, mercado e ativo (nulo = mercado): positivos, negativos, neutros, número de fontes, `model_version` | única, com `nulls not distinct` |

- RLS com leitura para `authenticated` e escrita só pelos jobs, com grants explícitos como em `20261229120000_b3_market_data.sql`.
- `news_sentiment` e `sentiment_daily` só são criadas na entrega 4.
- Guardar só texto ligado a um ativo ou a termos de mercado; o feed do Valor também traz notícia policial.
- **Retenção:** 90 dias em `news_items`, com exclusão em cascata; `sentiment_daily` é permanente. Estimativa: até 300 textos por dia, 27 mil linhas, na casa de 15 MB. Medir após uma semana.

## Código

```
server/app/news/
  models.py      NewsItem, NewsKind, SentimentLabel, NewsSourceError
  ports.py       NewsProvider, SentimentClassifier
  providers/     rss.py (um adaptador, vários feeds), b3_plantao.py, cvm_ipe.py
  classifiers/   finbert.py; llm.py só se vencer a comparação
  matching.py    texto -> ativos
  config/        sources.yml (feeds ligados), aliases.yml (nomes de empresa)
```

```python
class NewsProvider(Protocol):
    source: str
    def fetch(self, since: datetime) -> list[NewsItem]: ...

class SentimentClassifier(Protocol):
    model_version: str
    def classify(self, titles: list[str]) -> list[SentimentResult | None]: ...
```

- **RSS:** `defusedxml`, que o projeto já usa, com os bytes baixados pelo cliente HTTP do projeto e limite de 5 MB. Os quatro feeds são RSS 2.0, então o `feedparser` não traria ganho.
- **Ligação com o ativo:** código exato; raiz de quatro letras na B3 (`TEND` liga a `TEND3`); nome da empresa por lista revisada à mão. Nomes ambíguos ("Vale", "Azul", "B3") exigem código ou contexto. No teste, "Itaú BBA" como fonte de análise se confundia com Itaú.
- **Repetição:** a mesma `url` não entra duas vezes. Mesma história em veículos diferentes conta como textos diferentes; por isso existe o mínimo de fontes.
- **Uma fonte com erro não derruba as outras.** O job termina com erro se todas falharem ou se a mesma fonte falhar 3 vezes seguidas.
- **FinBERT:** `transformers` no grupo `ml`, na imagem `crypto-ml`. Pesos em versão fixa (`c3bf75c85f9b1b0dd257d688822d64390420936c`), em cache do Actions e carregados com `weights_only=True`.

| Job | Imagem | Quando |
|---|---|---|
| `news` | `crypto-jobs` | os três horários acima, em `news_jobs.yml` |
| `news-sentiment` (entrega 4) | `crypto-ml` | após `news`, no mesmo workflow; classifica o que não tem rótulo da versão atual |

## API

| Rota | Resposta |
|---|---|
| `GET /api/v1/assets/{market}/{symbol}/news?limit=&before=` | notícias e documentos, do mais novo ao mais antigo |
| `GET /api/v1/news?market=` | notícias do mercado |
| `GET /api/v1/assets/{market}/{symbol}/moves?limit=` | variações fortes, com a do Ibovespa e os textos da janela |
| `GET /api/v1/portfolios/{id}/news-highlights` | variações fortes do último pregão e fatos relevantes, só dos ativos da carteira |
| `GET /api/v1/assets/{market}/{symbol}/sentiment` (entrega 4) | `status` (`ok` ou `insufficient_data`), contagens, fontes, janela, `model_version` |
| `GET /api/v1/markets/{market}/sentiment` (entrega 4) | idem, do mercado |

Tabela ausente responde 503 só nessas rotas. Com `insufficient_data`, a API manda as contagens e nunca um resumo do tom.

## Riscos

| Risco | O que fazer |
|---|---|
| **Instrução escondida em manchete**, se houver IA | Classificar só com lista fechada: entra `id` e título delimitado, sai JSON com `id` e um de três rótulos. Resposta fora disso é descartada. Sem ferramentas, sem texto livre publicado, e a etapa da IA não recebe a chave do Supabase. Lote de até 20, porque uma manchete maliciosa pode afetar as vizinhas. Testes com casos de ataque |
| Manchete com código ou link malicioso | Texto puro, nunca `v-html`; aceitar só `https` e domínio da lista da fonte; link com `rel="noopener noreferrer"` |
| Feed adulterado ou gigante | Limites de tamanho, de itens e de tempo; o job nunca segue links do conteúdo |
| Texto plantado para mudar o tom | Só veículos escolhidos à mão, sem rede social; mínimo de fontes; não alimenta previsão nem ordem |
| Fonte muda, bloqueia ou pede para sair | Uma linha desliga a fonte; `ingestion_runs` mostra a queda; apagar por `source` |
| Ligação errada entre texto e ativo | Conferência manual e lista de nomes versionada |
| Pessoa confundir tom com recomendação | Textos da seção 6 e revisão na etapa de design |

## Design

Entregue em 30/12/2026, no [Design.md](../design/Design.md): notícias no Início (seção 2), blocos da página do ativo e componente futuro de tom (seção 8), rotas e campos (seção 13, Fase 9). As duas pendências, a rota `/portfolios/{id}/news-highlights` e o fim da janela de "Por que mexeu?", estão resolvidas em "Back-end entregue".

## Ordem de implementação

Cada entrega é um PR pequeno e útil sozinho.

- [ ] **0. Teste no GitHub Actions**, só leitura: as fontes da lista "Entram", 3 dias, 3 vezes por dia. Fonte que falhar sai antes de criar tabela. **Parcial:** duas rodadas em 30/12/2026, todas responderam.
- [x] **1. Coleta:** `news_items`, `news_item_assets`, `news_sources`, adaptadores RSS, B3 e CVM, job `news` e retenção.
- [x] **2. Notícias no app:** rotas de notícias e bloco na página do ativo.
- [x] **3. "Por que mexeu?"**: rotas `moves` e `news-highlights` e telas.
- [ ] **4. Sentimento:** quatro semanas de coleta, 300 rótulos, comparação e, **só se passar**, tabelas, job, rotas e tela.

## Back-end entregue (30/12/2026)

### Decisões

| Decisão | Por quê |
|---|---|
| A janela de "Por que mexeu?" termina no fechamento do pregão | texto publicado depois não pode ter mexido no preço daquele dia; conta para a sessão seguinte |
| Variação forte também exige 1 ponto percentual de diferença para o índice | sem isso, um ETF que copia o Ibovespa teria "variação forte" de 0,1% |
| Existe `GET /portfolios/{id}/news-highlights` | o Início resolve tudo em uma chamada |
| "Desde o último pregão" conta do fechamento anterior a ele | inclui o fato relevante publicado antes da abertura |
| A ligação usa mercado e símbolo, não `assets.id` | os ativos de cripto ainda não estão em `assets` |
| Tabela `news_sources` | a tela mostra "Atualizado às…", e `ingestion_runs` não é legível pela API |
| `time_known` na resposta | a CVM só informa o dia. Sem a hora, o documento só entra em "Por que mexeu?" se o dia inteiro couber na janela |
| Só ativos que recebem preço | os demais não têm variação a explicar, e a tabela ficaria várias vezes maior |
| A CVM só acrescenta o que a B3 não publicou | as duas publicam o mesmo documento, com título e link diferentes |

### Teste das fontes no GitHub Actions

Duas rodadas, às 06:11 e 06:24 UTC de 30/12/2026; a segunda usou os adaptadores reais e leu 48 horas. **Os 3 dias pedidos não foram cumpridos.** Todas entram ligadas; `news_sources` e `ingestion_runs` mostram se alguma parar.

| Fonte | Resultado | Itens |
|---|---|---|
| B3 | HTTP 200, 0,8 s | 1.084 |
| CVM | HTTP 200, 0,4 s | 172 |
| InfoMoney | HTTP 200, 28 s com as pausas entre páginas | 254 |
| Valor | HTTP 200, 0,8 s | 100 (só as últimas 16 horas cabem no feed) |
| Valor Investe | HTTP 200, 0,3 s | 15 |
| Agência Brasil | HTTP 200, 0,9 s | 10 |

### Ensaio com dados reais, em banco local descartável

Primeira coleta de 30 dias, com 47 ativos da B3 e o Bitcoin: 737 textos, 664 kB. A segunda rodada, logo depois, não criou linha.

- **Ligação:** nas 50 ligações de notícia do ensaio, conferidas por um agente de IA, nenhuma errada. Falta a conferência de 100 textos por uma pessoa.
- **CVM:** no período que a B3 cobre, todos os documentos da CVM já estavam na B3. Ela serve de reserva e cobre o que ficou fora dos 30 dias da B3.
- **Ideia para depois:** o título da CVM diz o assunto ("Petrobras aprova Plano de Negócios 2027-2031"), e o da B3 só diz "Fato relevante". Trocar o título quando a CVM publicar, dias depois, ajudaria a pessoa.

### Limites conhecidos

- O feed do Valor cobre cerca de 16 horas. Se o agendamento do GitHub falhar por mais que isso, há perda.
- Título da B3 vem sem acento; só os assuntos mais comuns foram corrigidos.
- Se a B3 ficar fora do ar por dias e a CVM publicar antes, um documento pode aparecer duas vezes.
- Ativo que entra em uma carteira começa a ter notícia a partir daí, sem o histórico.

## Telas entregues (30/12/2026)

| Decisão | Por quê |
|---|---|
| Só sai de "Notícias e documentos" o que está **na tela** em "Por que mexeu?" | a API manda até 20 textos do período e a tela mostra 3; os outros sumiriam dos dois blocos |
| Fato relevante no Início: o do ativo de maior peso **que ainda não está na lista** | a lista não repete ativo; assim a vaga não se perde |
| O mesmo documento em dois ativos vira um item: "PETR4 e PETR3 publicaram um fato relevante" | é um documento só |
| "Veja o que saiu nesse dia" exige que a variação seja do pregão mostrado no Início | a cópia do aparelho pode ser de outro dia |
| Endereço sem `https` aparece como texto, sem link | a manchete e a fonte continuam úteis |
| Sem nenhuma coleta concluída (`updated_at` nulo) e sem textos, "Notícias e documentos" não aparece | ainda não dá para dizer que não há notícia |
| Se as notícias falham no Início, a lista segue sem elas e sem aviso | conteúdo de apoio, como na página do ativo |

O link do fato relevante abre sempre em "Notícias e documentos", como no design. Se o documento estiver em "Por que mexeu?", ele fica mais acima na mesma página.

## Critérios de aceite

- Rodar `news` duas vezes seguidas não cria linha nova na segunda, salvo notícia publicada no intervalo.
- Uma fonte fora do ar não impede as outras de gravar, e a falha aparece em `ingestion_runs`.
- 95% de acerto na ligação com o ativo em 100 textos conferidos à mão.
- Em 14 dias, há coleta concluída antes das 10h de Brasília em pelo menos 12.
- Nenhum texto guardado além de manchete, link, data e fonte.
- Toda variação explicada tem ao menos um link; sem texto na janela, aparece a frase de ausência.
- Ativo abaixo do mínimo mostra "dados insuficientes", com teste automático.
- Manchetes com HTML, `javascript:` e instruções para IA passam por teste e não mudam a tela nem o formato da classificação.
- Sentimento só vai ao ar com o resultado dos 200 textos registrado.

## Decisões do mantenedor

1. Pedir permissão a Suno, Money Times e Seu Dinheiro, que mais que dobram a cobertura.
2. Reservar cerca de duas horas para rotular os 300 textos, mais a repetição de 60.
3. Confirmar o Plantão da B3 como fonte. A consulta é pública, mas não é uma API documentada, como outras já aceitas no ADR-0006.

Termos a incluir no `CONTEXT.md` na entrega 1: **notícia**, **documento oficial**, **tom das notícias**, **humor do mercado** e **dados insuficientes**.
