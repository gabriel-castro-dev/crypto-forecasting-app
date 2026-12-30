# Fase 7 — Cripto: carteira e ordens na Binance

ADRs: 0005, 0007, **0010**, **0011**, **0012** · Etapas: plano, **design**, back-end, front-end, fechamento · Depende das Fases 3 e 5

## Objetivo

- **7A.** Ver a carteira cripto em reais, ao lado da carteira da B3, com o menor risco possível.
- **7B.** Enviar ordem real à Binance, com confirmação da pessoa.

As duas são independentes: a 7A é útil sozinha e não espera a 7B.

## Recomendação

**Fazer primeiro a 7A sem chave nenhuma: lançamento à mão (A1) e, depois, o arquivo da Binance (A2).** Custa zero, roda no que já existe e não cria segredo para vazar. A chave de leitura (A3) e as ordens (7B) esperam o servidor com IP fixo.

Três motivos:

1. **A chave não resolve o principal.** Ela mostra bem *quanto* a pessoa tem, mas mal *quanto pagou*. A Binance só devolve negócios [par a par, em janelas de até 24 horas](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md), e conversões em [janelas de 30 dias](https://developers.binance.com/docs/convert/trade/Get-Convert-Trade-History). Preço médio viria do arquivo ou da pessoa de qualquer jeito.
2. **O Render grátis não serve para guardar chave** (seção 1).
3. Lançamento, preço médio, importação com prévia e exclusão de conta já existem e podem ser reaproveitados.

## 1. O que a hospedagem atual impede

| Fato | Fonte | Consequência |
|---|---|---|
| A API está no Render grátis, na Virgínia (EUA), e a região não muda depois de criada | `render.yaml` | Desenvolvedores relatam erro 451 em `api.binance.com` a partir dos EUA ([fórum da Binance](https://dev.binance.vision/t/api-error-451-unavailable-for-legal-reasons/13828)). O projeto já evita esse host nos jobs. **Provável, não testado no Render** |
| A saída usa faixas inteiras de IP, [divididas com todos os serviços da região](https://render.com/docs/outbound-ip-addresses) | Render | Mesmo que a Binance aceitasse a faixa, a trava valeria para outros clientes do Render. Não protege |
| IP dedicado exige plano Pro: [US$ 25 + US$ 100 por mês](https://render.com/pricing) | Render | Descartado. A KVM 1 sai por [R$ 29,99/mês](https://www.hostinger.com/br/servidor-vps) no plano de 24 meses, com IP dedicado e servidor no Brasil |
| Chave comum (HMAC) sem trava de IP [só pode ler](https://www.binance.com/en/support/faq/how-to-create-api-keys-on-binance-360002502072) | Binance | Daria para ler sem IP fixo, mas o ADR-0010 exige a trava. Ordem fica impossível |
| Chave gerada pela própria pessoa (Ed25519 ou RSA) pode ganhar outras permissões sem IP | mesma página | O app tem de recusar chave sem trava, e não confiar só na Binance |

**Validade da chave, hoje:**

- A regra que tirava a permissão de negociar após 90 dias [deixou de valer em 24/10/2023](https://www.binance.com/en/support/announcement/11e4c2f44e7a47b9b5fc0e479c0b256f). Muitos guias ainda a repetem.
- Chave sem trava de IP e parada por 30 dias [é apagada](https://www.binance.com/en/blog/security/8638066848800196896).
- Saque só pode ser ligado com IP travado. O app recusa essa permissão sempre.

O mesmo texto da Binance diz para **nunca compartilhar a chave com terceiros**. Pedir a chave vai contra essa orientação, e a tela precisa dizer isso. É mais um motivo para o caminho sem chave ser completo, e não um quebra-galho.

## 2. Comparação dos caminhos (7A)

| | À mão (A1) | Arquivo da Binance (A2) | Chave de leitura (A3) |
|---|---|---|---|
| Custo | zero | zero | KVM 1 |
| Segredo guardado | nenhum | nenhum; arquivo descartado | sim, cifrado |
| Se vazar | o que já vale para a B3 | igual | patrimônio exposto; não movimenta dinheiro |
| Quantidade | o que a pessoa digitar | calculada das linhas | exata, inclusive Earn |
| Preço médio | sim | sim, com lacunas | ruim |
| Funciona com outras corretoras | sim | um leitor por corretora | um adaptador por corretora |
| Trabalho da pessoa | alto se negocia muito | baixo, mas repetido | uma vez |

### O arquivo da Binance

Existe. Fica em Ativos > Histórico > exportar registros de transação ([ajuda da Binance](https://www.binance.com/en/support/faq/detail/990afa0a0a9341f78e7a9298a9575163)). Os nomes dos menus em português precisam ser conferidos.

- **Formato:** CSV, às vezes dentro de `.zip`. **A Binance não documenta as colunas.** Pela [documentação não oficial](https://github.com/marco-eckstein/binance-transaction-history-docs), as principais são `UTC_Time`, `Account`, `Operation`, `Coin` e `Change`: uma linha por moeda que entrou ou saiu.
- **Período:** históricos longos pedem mais de um arquivo; a cota mensal é de 15 a 40 e o link dura 7 dias.
- **Sem identificador:** duas linhas iguais podem ser legítimas. A impressão digital que conta repetições (fase 3) resolve.

| O que | Está no arquivo? |
|---|---|
| Compra e venda à vista, com taxa | sim, em linhas separadas: o que entrou, o que saiu e a taxa |
| Conversão (`Binance Convert`) | sim |
| Depósito e saque de cripto | sim, mas **sem quanto a pessoa pagou** |
| Earn: aplicação, resgate e rendimento | sim |
| Taxa de compra com cartão ou moeda local | não, segundo a mesma documentação |
| P2P | relatos de terceiros dizem que sai em outro arquivo. **Conferir com arquivo real** |

**Portão da A2:** um arquivo real do mantenedor, sem a coluna de usuário, com pelo menos uma compra, uma conversão e um rendimento. Sem isso, a A2 não começa. O formato pode ter mudado, e a fase 3 já mostrou o custo de escrever leitor sem exemplo.

## 3. Regras da carteira cripto

### Moeda e câmbio

**Tudo em reais, convertido por USDT/BRL da Binance**, lido de graça e sem chave em `data-api.binance.vision`. Testado em 30/12/2026.

| Taxa | 29/12/2026 | Fim de semana | Histórico | Uso |
|---|---|---|---|---|
| **USDT/BRL da Binance**, fechamento do dia UTC | 5,6846 | sim | desde 13/10/2020 | custo e valor |
| [PTAX venda](https://dadosabertos.bcb.gov.br/dataset/dolar-americano-usd-todos-os-boletins-diarios), Banco Central, dado aberto | 5,6797 | não | décadas | custo de compras anteriores a 13/10/2020 |

- **Por que não a PTAX em tudo:** os preços do app são em USDT, não em dólar, e cripto negocia sábado e domingo. Usar uma taxa no custo e outra no valor criaria ganho ou perda que não existiu.
- **O valor em reais digitado pela pessoa vence sempre.** A conversão só entra quando ela informa em dólar ou quando o arquivo traz uma troca.
- A taxa usada fica guardada no lançamento: mudar a fonte depois não altera o passado.
- Imposto pode pedir outra taxa. Esta conta é de acompanhamento, e a tela diz isso. Cálculo de imposto de cripto está fora desta fase.

**Preço:** último dia fechado (00:00 UTC, 21h de Brasília) para a moeda **e** para o câmbio. Misturar preço da hora com câmbio de ontem daria um valor que nunca existiu.

### Moedas estáveis, trocas e taxas

| Caso | Regra |
|---|---|
| USDT, USDC e outras estáveis | são posições como as demais, com preço em reais. **Não são tratadas como dinheiro nem como US$ 1 exato** |
| Saldo em reais na corretora | fora da carteira, como o saldo em conta na B3 |
| Trocar uma moeda por outra | dois lançamentos ligados: venda do que saiu e compra do que entrou, pelo mesmo valor em reais |
| Taxa na moeda comprada | entra a quantidade líquida; o custo é o total pago |
| Taxa em BNB | venda do BNB usado, pelo valor do dia, e o mesmo valor soma ao custo da compra |
| Rendimento do Earn e airdrop | novo tipo `reward`: soma quantidade com **custo zero** e aparece como rendimento recebido |
| Aplicar ou resgatar no Earn | não muda nada: a moeda continua da pessoa |
| Depósito e saque | não viram lançamento sozinhos. São listados, e a pessoa escolhe: "Já contei", "Informar quanto paguei" ou "Saiu de vez" |
| Margem, futuros, empréstimo e NFT | fora; linhas listadas como não consideradas |

**Preço médio:** um por moeda, somando todos os lugares, com o `ledger.py` atual. Mover de uma corretora para outra não é venda nem muda o preço médio. Saber *onde* está cada moeda fica para quando houver uma segunda corretora ligada.

**Exemplo que vira teste:**

1. Compra de 1.000 USDT por R$ 5.700 e de 0,1 BNB por R$ 250.
2. Troca de 500 USDT por 0,01 BTC, com USDT a R$ 5,60. Taxa de 0,001 BNB, com BNB a R$ 2.600.

| | Quantidade | Custo | Resultado realizado |
|---|---|---|---|
| USDT | 500 | R$ 2.850,00 | −R$ 50,00 |
| BNB | 0,099 | R$ 247,50 | R$ 0,10 |
| BTC | 0,01 | R$ 2.802,60 | |

Conferência: 5.900,10 de custo + 49,90 de perda = 5.950 colocados.

### Junto da B3, sem somar errado

A carteira cripto é **outra carteira**, com `market = 'crypto'`. A da B3 continua recusando cripto.

| Número | B3 e cripto juntos? |
|---|---|
| Valor total em reais | **sim**, com as duas partes logo abaixo e a data de cada uma |
| Quanto mudou no dia | não: os dias fecham em horas diferentes |
| Rentabilidade, CDI e Ibovespa | não: cada carteira tem a sua. Cripto se compara ao CDI e ao Bitcoin em reais |
| Raio-X, proventos e "Vendas e imposto" | não; em cripto essas partes não aparecem nesta fase |
| Simulado | nunca entra |

Se uma parte não tem preço, o total diz "sem contar 2 moedas sem preço". Se a consulta de cripto falhar, o Início mostra só a B3, com esse nome, e nunca um total menor sem aviso.

## 4. Entrega da 7A

### Banco (migration nova)

| Tabela | Mudança |
|---|---|
| `portfolios` | coluna `market` (`b3` por padrão); no máximo uma carteira cripto real por pessoa |
| `portfolio_transactions` | colunas `group_id` (liga as partes da troca), `fx_rate` e `fx_source`; tipo `reward`; origem `binance`; `source_symbol` aceita de 1 a 20 caracteres; `price` com 18 casas, porque PEPE e SHIB custam frações de centavo |
| `import_batches` | relatório `binance_transactions` (A2) |
| `import_into_portfolio` | passa a ler custos, grupo e câmbio (A2) |
| `assets` | função que cria a moeda só se o par existir em `symbols`; USDT entra como `USDTBRL`, com moeda `BRL` |
| `activate_held_assets` | hoje só olha a B3; passa a incluir cripto, com limite próprio de 100 moedas |

- **Preço diário em `daily_bars`**, para as moedas de carteira e para `USDTBRL`. **Não usar `klines_1d`:** ter linha ali torna o ativo "rastreado" e o coloca nas previsões. Assim, `asset_closes` serve aos dois mercados.
- RLS, grants por coluna e limites da fase 3 valem para as colunas novas.
- Exportar e apagar conta precisam cobrir tudo isso.

### Job

Passo novo no job diário de cripto: preços das moedas em carteira e de `USDTBRL`, com histórico desde o primeiro lançamento. Falha aqui não para a coleta nem as previsões. Usa o host público que já funciona no GitHub Actions.

### API

| Rota | Mudança |
|---|---|
| `GET /portfolios` | **continua devolvendo só a B3**; `?market=crypto` traz a de cripto. O site em produção pega a primeira carteira real da lista e abriria a errada |
| `POST /portfolios` | aceita `market` |
| `GET /portfolios/overview` | nova: valor em reais por mercado, data de cada um, total e o que ficou sem preço |
| `POST /portfolios/{id}/transactions` | cripto só na carteira cripto; valor total em `BRL` ou `USD` |
| `POST /portfolios/{id}/swaps` | nova: grava as partes da troca juntas ou nenhuma. Para corrigir, exclui e lança de novo |
| `/summary`, `/performance` | leem os dois mercados; em cripto, todo dia é sessão e a referência é o Bitcoin |
| `/imports/preview`, `/imports` | aceitam o CSV da Binance na carteira cripto (A2) |

Tabela ou coluna ausente responde 503 só nas rotas de cripto. A carteira da B3 não pode cair antes de a migration ser aplicada.

### Leitura do arquivo (A2)

- Novo `app/portfolio/binance_statement.py`, no molde de `b3_statement.py`: em memória, limites de tamanho e linhas, `.zip` só com CSV e tamanho descompactado conferido.
- Linhas com o mesmo instante e a mesma conta formam um grupo. Uma moeda que saiu, uma que entrou e taxas viram uma troca. **Grupo ambíguo é listado, nunca adivinhado.**
- `User_ID` não é lido, gravado nem registrado.

### Telas para o design

| Tela | O que precisa mostrar |
|---|---|
| Início | total com as partes "Bolsa" e "Cripto"; só uma das duas; cripto indisponível; valores ocultos |
| Carteira | seletor Bolsa/Cripto, posições em reais, desempenho contra CDI e Bitcoin; vazia; moeda sem preço; custo desconhecido |
| Adicionar em cripto | "Lançar" e "Trazer arquivo da Binance" (só quando a A2 existir) |
| Lançar | comprei, vendi, troquei, já tenho; valor em R$ ou US$, com a taxa usada visível e editável |
| Importar | como baixar o arquivo; prévia com o que entra, o que já existe e o que não foi considerado |
| Resolver | depósitos e saques, uma moeda por vez, com as três respostas |
| Ativo cripto | bloco "Na sua carteira", hoje ausente |

Todas em claro e escuro, desktop e celular. O `Design.md` diz hoje que a Carteira só reúne B3; isso muda junto.

### Critérios de aceite

- [ ] O exemplo da seção 3 bate centavo por centavo.
- [ ] Carteira da B3 com os mesmos números de antes, com e sem carteira cripto.
- [ ] Com o site atual em produção e a API nova, a carteira aberta continua sendo a da B3.
- [ ] Moeda sem preço ou câmbio aparece fora do total, com aviso.
- [ ] Moeda de menos de um centavo não perde o custo por arredondamento.
- [ ] Compra em dólar pelo preço de fechamento, vista no mesmo dia (inclusive sábado ou domingo), dá resultado zero antes das taxas.
- [ ] Moeda em carteira fora das previsões não passa a ser rastreada.
- [ ] Pessoa não lê nem altera a carteira cripto de outra; apagar a conta não deixa linha.
- [ ] A2: importar o mesmo arquivo duas vezes, ou arquivos de períodos sobrepostos, não duplica.
- [ ] A2: arquivo real do mantenedor bate com as quantidades vistas na Binance, ou a diferença é explicada.

## 5. A3: chave de leitura (depois do IP fixo)

Serve para **conferir quantidades e atualizar sozinha**, não para trazer custo. A diferença entre a Binance e o app aparece como na B3 e nunca é corrigida sem a pessoa.

- **Par Ed25519 criado no servidor.** A pessoa cadastra na Binance a chave **pública** e cola no app só o identificador. O segredo nunca passa pelo navegador, e a Binance [recomenda esse tipo](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md). Refina o ADR-0010 sem contrariá-lo.
- **Conferir as permissões** em [`GET /sapi/v1/account/apiRestrictions`](https://developers.binance.com/docs/wallet/account/api-key-permission) ao cadastrar, a cada dia e antes de cada ordem. Lista do que é **aceito**: leitura e IP travado. Qualquer outra permissão ligada, inclusive uma que o app não conheça, recusa a chave.
- **Saldos:** conta à vista, carteira de fundos e Earn. Conferir se o Earn flexível aparece também na conta à vista, para não contar duas vezes.
- **Apagar no app não apaga na Binance.** A tela leva a pessoa até lá.

### Guarda do segredo

| Tema | Regra |
|---|---|
| Cifra | AES-256-GCM da biblioteca `cryptography`, já instalada como dependência indireta; declarar no `pyproject` |
| Envelope | uma chave de dados por registro, cifrada pela chave mestra. É o recomendado por [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html) e [Google](https://docs.cloud.google.com/kms/docs/envelope-encryption), e trocar a mestra não exige decifrar os segredos |
| Contra troca de linha | dono, id do registro e versão entram como dado autenticado: copiar o texto cifrado para outra pessoa não abre |
| Chave mestra | arquivo só do processo que assina, fora do banco, do repositório e da imagem. A OWASP desaconselha variável de ambiente |
| Rotação | `key_version` em cada registro; recifrar tudo, conferir e só então aposentar a antiga. Trocar a cada ano e após suspeita. **Ensaiar antes de abrir** |
| Cópia da mestra | uma, fora da VPS, com o mantenedor. Se ela se perder, as pessoas cadastram a chave de novo |
| Log | nunca: segredo, assinatura, URL assinada, identificador completo da chave, saldo, corpo da resposta. Pode: id interno, operação, código de erro, duração. Conferir o log das bibliotecas HTTP, que costuma trazer a URL |

## 6. 7B: ordens reais

### O que precisa existir antes

1. KVM 1 no Brasil, com IP fixo e a API migrada.
2. A3 em uso, sem incidente.
3. Fluxo completo na testnet.
4. Revisão de segurança por quem não escreveu o código.

### Fluxo

O da fase 5, com um executor novo, `binance`:

`confirmed` → `pending` (gravado **antes** do envio) → `filled`, `partially_filled`, `cancelled`, `expired`, `rejected` ou `unknown`.

| Regra | Detalhe |
|---|---|
| Só par em reais | 18 pares ativos em 30/12/2026, entre eles BTC, ETH, SOL, USDT e USDC. A pessoa vê e limita em reais, sem câmbio no meio |
| Sem ordem "a mercado" pura | "Preço do momento" vira ordem limitada com teto de 0,5% sobre o preço da tela, que executa na hora ou cancela o resto. Protege de um salto de preço |
| Regras do par | quantidade mínima, passo e valor mínimo (R$ 10 em BTCBRL) vêm de `exchangeInfo`, consultado na hora |
| Limites | por ordem e por dia, em reais, conferidos na mesma transação que muda o estado |
| Preço e quantidade executados | só da resposta autenticada da Binance |
| Depois de executar | lança na carteira cripto com as taxas reais, inclusive em BNB; repetir não duplica |

**A Binance não protege sozinha contra ordem duplicada:** ela só exige identificador único [entre ordens abertas](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md). Uma ordem já executada não impede outra igual. Por isso:

- `orders.id` vai como `newClientOrderId` e é enviado **uma única vez**.
- Queda de rede ou erro 5xx vira `unknown`: a documentação avisa que a ordem pode ter entrado.
- O app consulta pelo identificador até ter resposta. "Não encontrada" só vale como não enviada depois de vencer a janela do pedido (5 s) e em consultas repetidas. Na dúvida, continua `unknown` e a pessoa é orientada a olhar na Binance.

### Isolamento

Hoje a API usa o token da pessoa e não tem `service_role`. Para ordem real isso não basta: **se a função que marca "executada" puder ser chamada com o token da pessoa, ela pode ser chamada direto no banco, com preço inventado.**

- Dois processos na VPS: a **API pública**, sem chave mestra, e o **executor**, sem porta aberta para a internet, que decifra, assina e fala com a Binance.
- O executor usa um papel próprio no Postgres, só com permissão de executar as poucas funções dele. Continua sem `service_role`.
- O texto cifrado das chaves é legível só por esse papel. A pessoa vê estado, permissões e data.
- Cada usuário só dispara ordem própria: o executor recebe o id da ordem confirmada e lê o resto do banco.

### Banco da A3 e da 7B

| Tabela | Conteúdo |
|---|---|
| `exchange_connections` | dono, corretora, estado, final do identificador, permissões vistas, última conferência |
| `exchange_secrets` | texto cifrado, chave de dados cifrada, `key_version`; só o executor lê |
| `exchange_balances` | última foto de quantidades (A3) |
| `orders` | aceita o executor `binance`; guarda símbolo negociado, teto, número da ordem na Binance e o resumo confirmado |
| `order_fills` | execuções, com id único da Binance, preço, quantidade, taxa e moeda da taxa |
| `trading_limits` | já existe; ganha as funções para ligar, desligar e mudar limites |

### Rotas da A3 e da 7B

| Rota | Para quê |
|---|---|
| `POST /connections` | cria o par e devolve a chave pública e o IP a cadastrar |
| `POST /connections/{id}/verify` | recebe o identificador, confere permissões e ativa |
| `GET /connections`, `DELETE /connections/{id}` | estado; apaga o segredo na hora |
| `POST /connections/{id}/sync` | atualiza saldos, com intervalo mínimo (A3) |
| `PUT /trading-limits/crypto` | muda limites e liga o envio; ligar ou aumentar pede login recente |
| `POST /trading-limits/crypto/disable` | desliga na hora, sem pedir nada |
| `POST /orders/preview`, `POST /orders` | as de hoje, com o executor `binance` |
| `POST /orders/{id}/refresh` | consulta de novo uma ordem incerta ou aberta |

"Login recente" pode usar o instante em [`amr`](https://supabase.com/docs/guides/auth/jwt-fields), no token do Supabase. Conferir se renovar o token mantém esse instante. Exigir segundo fator para ligar ordens reais é recomendado e não tem custo de serviço.

### Testnet

A [testnet](https://testnet.binance.vision/) é gratuita, usa saldo fictício e pede login do GitHub, que é do mantenedor. É apagada cerca de uma vez por mês, sem aviso, então nenhum teste pode depender de histórico.

**Ela não tem as rotas `/sapi`:** conferência de permissões, Earn e fundos não podem ser testados lá. Essa parte usa respostas gravadas e, por fim, a chave do próprio mantenedor. A validação sem envio existe também em produção (`/api/v3/order/test`).

### Telas para o design

Conectar (passo a passo, com o aviso de que a Binance desaconselha passar chaves a terceiros), conexão ativa, permissão a mais recusada, conexão quebrada, limites, desligar tudo, resumo da ordem **real** bem diferente do simulado, enviando, executada, parcial, recusada e **"Ainda não sabemos se a ordem entrou"**.

### Critérios de aceite

- [ ] Chave com saque, sem trava de IP ou com permissão desconhecida é recusada, no cadastro e depois.
- [ ] Segredo ausente de resposta, log, erro e exportação, com teste que procura por ele.
- [ ] Texto cifrado copiado para outra pessoa não abre; rotação ensaiada.
- [ ] A pessoa não consegue marcar a própria ordem como executada chamando o banco direto.
- [ ] Rede cortada antes, durante e depois do envio nunca gera segunda ordem.
- [ ] Dois envios ao mesmo tempo não passam do limite diário.
- [ ] Desligar entre a confirmação e o envio impede o envio.
- [ ] Execução parcial, taxa em BNB e reinício do executor no meio conferidos.
- [ ] Revisão de segurança sem item crítico ou alto aberto.

## 7. Modelo de ameaças resumido

Complementa [carteira](../seguranca/2026-12-30-carteira.md) e [ordens](../seguranca/2026-12-30-ordens.md). O completo é escrito antes do código da A3.

| Ameaça | Parte | Gravidade | Resposta |
|---|---|---|---|
| CSV gigante, `.zip` malicioso ou fórmula | A2 | Alta | limites da fase 3; nada é executado |
| `User_ID` ou valores em log | A2 | Alta | coluna não lida; log só com contagens |
| Encher o banco com moedas inventadas | A1, A2 | Média | só pares conhecidos, até 100 moedas acompanhadas |
| Banco vazado | A3 | Alta | segredos cifrados, chave mestra fora dele |
| Chave vazada | A3, 7B | Alta | só funciona no nosso IP; sem saque |
| **Servidor invadido** | A3, 7B | **Crítica** | não dá para eliminar: executor isolado, ordem opcional, limites baixos, desligar geral e aviso para apagar as chaves na Binance |
| Perda por negociação forçada, mesmo sem saque | 7B | Crítica | só pares em reais permitidos, teto de preço, limites por ordem e por dia |
| Token da pessoa roubado | 7B | Alta | login recente ou segundo fator para ligar e aumentar limites |
| Ordem duplicada | 7B | Crítica | envio único, estado `unknown`, consulta |
| Execução forjada pela pessoa | 7B | Alta | papel próprio do executor |
| Página falsa pedindo chave | A3 | Alta | o app nunca pede o segredo, e a tela diz isso |

## 8. Entregas

Cada linha é um PR pequeno. Design aprovado antes de A1.2.

| # | Entrega | Espera |
|---|---|---|
| **A1.1** | Design da carteira cripto e do Início | aprovação deste plano |
| A1.2 | Migration, preços diários e câmbio | A1.1 |
| A1.3 | Cálculo: troca, taxa, rendimento e câmbio | A1.2 |
| A1.4 | Rotas e OpenAPI | A1.3 |
| A1.5 | Telas: carteira, lançar e Início | A1.4 |
| A2.1 | Leitor do CSV, com prévia | arquivo real |
| A2.2 | Importação e telas | A2.1, A1.5 |
| B0 | VPS, IP fixo, migração da API e cópia de segurança | decisão de gasto |
| A3 | Modelo de ameaças, cofre, conexão e conferência de saldo | B0 |
| B1 | Executor na testnet, atrás de chave geral desligada | A3 |
| B2 | Limites, login recente, telas de ordem real | B1 |
| B3 | Revisão de segurança e correções | B2 |
| B4 | Primeira ordem real, só do mantenedor, no valor mínimo | B3 |
| B5 | Abrir por convite, limite inicial de R$ 200 por ordem e R$ 500 por dia | B4 sem incidente |

## 9. Riscos

| Risco | O que fazer |
|---|---|
| CSV muda ou difere do descrito | arquivo real como portão; leitor recusa o que não conhece |
| Depósito sem custo deixa o resultado incompleto | mostrar "custo desconhecido", nunca zero |
| Moeda sai da Binance e perde o preço | último preço com a data; fora do total depois de 7 dias |
| Câmbio e preço dependem da Binance | taxa guardada no lançamento; PTAX como alternativa manual |
| Regras do Brasil em transição: o pedido de licença de ativos virtuais do grupo Binance [seguia em análise em 11/2026](https://finsidersbrasil.com.br/2026/11/bc-concede-licenca-de-dtvm-a-foxbit-e-de-cambio-para-binance/) | adaptador por corretora; conferir de novo antes da B1 se contas brasileiras seguem na mesma API |
| A VPS passa a ser responsabilidade nossa: atualização, firewall, cópia, queda | entrega B0 própria, antes de qualquer chave |

## 10. O que o mantenedor decide

1. **Começar pela 7A sem chave?** Recomendado: sim.
2. **Somar B3 e cripto no valor total do Início?** Recomendado: sim, só o valor, com as partes separadas.
3. **USDT/BRL da Binance como câmbio?** Recomendado: sim.
4. **Fornecer um CSV real da Binance**, sem a coluna de usuário. Só a A2 depende disso.
5. **Quando contratar a KVM 1** (R$ 719,76 por 24 meses). Recomendado: só depois de a A1 estar em uso e se a 7B ainda interessar.

Aprovadas 1 a 3, registrar um ADR com carteira separada por mercado e câmbio. Antes da A3, outro com o par Ed25519, o envelope e o executor isolado, atualizando o ADR-0010.

## Não verificado

- Erro 451 a partir do Render, e quantos IPs ou se faixas são aceitos na trava da Binance.
- Colunas atuais do CSV, P2P e nomes dos menus em português.
- Termos de uso da Binance sobre aplicativos de terceiros: a página não abriu para leitura automática. **Ler antes da A3.**
- Se contas brasileiras têm limitação própria na API.

## Fora do escopo

Saque, transferência, margem, futuros, robôs e ordens automáticas; aplicar no Earn; imposto e declaração de cripto; outras corretoras (fase 10). **Depósito por Pix pela API** segue sem promessa: só entra depois da B5, com teste próprio.
