# Fase 3, complemento — Fundos de investimento

30/12/2026 · Back-end entregue; a tela dos fundos espera o desenho novo · ADRs: 0005, 0006 · Contrato: `server/app/portfolio/off_exchange.py`

## Objetivo

A Área do Investidor da B3 não mostra fundos. A pessoa baixa no Inter o extrato de fundos em PDF, envia na mesma tela da planilha e vê quanto tem, quanto rendeu e quanto sobraria depois do imposto.

## O que foi feito

- [x] Leitor do PDF do Inter: vários fundos, aplicação, resgate, come-cotas e saldo.
- [x] Tabelas, RLS, limites e desfazer: `supabase/migrations/20261230190000_funds.sql`.
- [x] Cadastro e cota diária da CVM: job `funds`, em `b3_jobs.yml`, de terça a sábado.
- [x] Importação aceita `.pdf` junto com `.xlsx`; a prévia lista os fundos.
- [x] `GET /portfolios/{id}/funds`, lançamento à mão, resposta sobre qual é o fundo e busca em `/funds`.
- [x] Exportar e apagar a conta incluem os fundos.
- [ ] Tela dos fundos na Carteira, com a pergunta "qual destes é o seu fundo?".
- [ ] Conferir com um extrato real que tenha **resgate** e **come-cotas**.

## Leitura do PDF

O texto sai do PDF fora de ordem, então cada valor é colocado pela posição na página, na coluna de título mais próxima. Depois a linha é conferida: cotas x valor da cota = bruto; bruto - IOF - IR = líquido. Se não fechar, a linha é recusada com o motivo. O total do extrato também é comparado com a soma dos fundos.

O `pypdf`, que o projeto já usa, informa a posição de cada texto. Não foi preciso outra biblioteca.

**Arquivo não confiável:** até 2 MB, 60 páginas e 20 segundos. O PDF é aberto em um processo separado, sem variáveis de ambiente do servidor e, no Linux, com teto de memória: um PDF malicioso pode travar a leitura, e só um processo pode ser encerrado. PDF com senha é recusado com explicação. Agência, conta, nome e o próprio arquivo não são guardados nem registrados em log.

## Cota diária da CVM

| Arquivo | Tamanho em 30/12/2026 | Uso |
|---|---|---|
| [Cadastro de fundos e classes](https://dados.cvm.gov.br/dados/FI/CAD/DADOS/) (`registro_fundo_classe.zip`) | 7 MB | achar o CNPJ e a regra de imposto. Guardamos cerca de 9 mil fundos, 1,3 MB |
| [Informe diário](https://dados.cvm.gov.br/dados/FI/DOC/INF_DIARIO/DADOS/) (`inf_diario_fi_AAAAMM.zip`) | 10 a 12 MB por mês, 49 MB aberto | cota de cada dia, só dos fundos que alguém tem |

- **Depois da Resolução CVM 175**, o informe traz o CNPJ da **classe** e o código da **subclasse** (`ID_SUBCLASSE`). Cada subclasse tem a própria cota.
- **Atraso:** na madrugada de 30/12, o dia 28 estava quase completo (23,8 mil linhas) e o dia 29 tinha 24. Conte com um ou dois dias úteis.
- **Correções:** o arquivo do mês e o do mês anterior são regravados todo dia; os mais antigos, uma vez por semana. O job relê os dois primeiros e busca os antigos uma vez por fundo, até 14 meses por rodada.
- **O pedido não usa a cota do mesmo dia.** No Inter, a aplicação conferida usou a cota do dia seguinte, e o saldo, a da véspera. O app acha o dia certo comparando a cota impressa com as publicadas.

## Qual é o fundo

O nome do extrato é curto e o da CVM é longo. O app compara só as palavras que distinguem um fundo do outro e respeita o tipo (FIA, FIM, RF). Se sobra um, liga sozinho; se há dúvida, devolve até cinco opções. Além disso, a cota impressa precisa aparecer na série da CVM: se nunca aparece, a série é de outro fundo e não é usada. A mesma conferência escolhe a subclasse.

Ficam fora do cadastro os fundos exclusivos, para investidor profissional, encerrados e de previdência.

## Imposto estimado

| Fundo | Imposto no resgate | Come-cotas |
|---|---|---|
| Ações | 15% | não há |
| Longo prazo | 22,5% até 180 dias; 20% até 360; 17,5% até 720; 15% depois | 15%, em maio e novembro |
| Curto prazo | 22,5% até 180 dias; 20% depois | 20%, em maio e novembro |
| Incentivado de infraestrutura | isento para pessoa física | não há |

IOF: de 96% a 3% do ganho nos primeiros 29 dias, zero a partir do 30º; não vale para fundo de ações.

Fontes: [Receita, Nova legislação sobre fundos de investimento](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/manuais/orientacao-tributaria/fundosdeinvestimento), perguntas 4 a 11; [Lei 14.754/2023](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/L14754.htm), arts. 17, 21 e 24, onde consta que a vigência da MP 1.303/2025, que mudaria as alíquotas, terminou; [Lei 12.431/2011](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2011/lei/l12431.htm), art. 3º, para os incentivados; [Decreto 6.306/2007](https://www.planalto.gov.br/ccivil_03/_ato2007-2010/2007/decreto/d6306.htm), art. 32 e Anexo, para o IOF.

| Decisão | Motivo |
|---|---|
| Cada aplicação é tributada sozinha: a perda de uma não reduz o imposto de outra | é como o extrato conferido calcula |
| Resgate tira primeiro as cotas mais antigas | a Receita aceita custo médio, por cota ou por certificado; o Inter não informa qual usa |
| Come-cotas reduz as cotas, mas não o valor investido | é imposto adiantado, não retirada. Ele é descontado do imposto do resgate |
| Enquanto o saldo do extrato for mais novo que a última cota da CVM, valem os números do banco, inclusive o imposto | são os do próprio banco |
| Prazo do fundo desconhecido: sem imposto estimado só depois de 360 dias | até lá, curto e longo prazo pagam o mesmo. O cadastro da CVM não informa o prazo de cerca de 3,7 mil dos 9,2 mil fundos |

## Regras da carteira

- **Reimportar** não duplica: impressão digital por linha, contando as iguais.
- **Lançamento à mão** que o extrato depois confirma (mesmo fundo, tipo e valor, até 5 dias de diferença) deixa de contar. Desfazer a importação o traz de volta.
- **Extrato que começa depois da primeira compra:** o custo fica desconhecido, e a API responde `has_missing_history`, sem inventar rendimento. No contrato comum, o custo vale o próprio valor.
- **Entre o pedido e a cota**, o dinheiro conta pelo valor aplicado, para o patrimônio não cair por um dia.
- **Planilha e PDF enviados juntos** formam uma importação só, gravada em uma transação (`import_statements`): ou entra tudo, ou nada. Desfazer tira os dois.
- **Antes da migration de fundos**, a prévia recusa só o PDF, com o motivo, e a planilha segue.

## Limites conhecidos

- Só o layout do Inter. As linhas de resgate e come-cotas foram feitas pelo formato da tabela, sem exemplo real; um nome diferente é recusado com motivo, e a diferença de cotas aparece como história incompleta.
- Prejuízo de resgate anterior, que o administrador pode abater, não entra na estimativa.
- Come-cotas entre um extrato e outro só aparece quando a pessoa importa o próximo.
- Cotas da CVM anteriores a 2021 não são buscadas.
- O job busca cotas de até 300 fundos diferentes, começando pelos mais comuns.
- O fato de um fundo ter cotas guardadas indica que alguém o tem, sem dizer quem.

## Para o patrimônio

`FundsService.book(portfolio_id)` devolve um `FundsBook`, que cumpre `OffExchangeBook`. Sem a migration, a leitura levanta `APIError`, que `is_missing_table` reconhece.
