# Fase 6 — Avisos

O mantenedor aprovou os nove textos em 30/12/2026. Na conferência final com as fontes oficiais, sete foram publicados e dois ficaram retidos, porque o texto precisava de correção de sentido. O aviso 5 foi corrigido e aprovado no mesmo dia: **oito publicados e um retido**. Plano: [fase 6](2026-12-30-fase-6-mudancas-e-imposto.md).

Os textos que valem são os arquivos em `web/app/content/mudancas/`: [como aprovar](2026-12-30-fase-6-mudancas-e-imposto.md#como-aprovar-um-aviso). As seções numeradas abaixo são o registro da pesquisa, com os rascunhos como foram aprovados.

| | Aviso | Vale desde | Situação |
|---|---|---|---|
| [x] | 1. LCI, LCA, CRI, CRA e LIG novos | 01/01/2027 | publicado |
| [x] | 2. FII e Fiagro que investem nesses títulos | 01/01/2027 | publicado |
| [x] | 3. JCP com 17,5% | 01/01/2026 | publicado |
| [ ] | 4. Dividendos acima de R$ 50 mil no mês | 01/01/2026 | **retido** por decisão do mantenedor, até confirmar a situação no STF |
| [x] | 5. Imposto mínimo para renda acima de R$ 600 mil | declaração de 2027 | publicado, com o texto corrigido |
| [x] | 6. DeCripto | 01/07/2026 | publicado |
| [x] | 7. Espera de 24 horas para enviar cripto | 01/01/2027 | publicado |
| [x] | 8. Empresas de cripto sem autorização | 06/11/2026 | publicado |
| [x] | 9. Troca de corretora sem resgatar | 02/01/2026 | publicado |

## Conferência de 30/12/2026

**Corrigidos depois da primeira aprovação** (o 4 segue retido; o 5 foi aprovado com o texto proposto)

- **Aviso 4, campo `when`.** O STF, em [decisão provisória de 26/12/2025](https://noticias.stf.jus.br/postsnoticias/stf-prorroga-prazo-para-aprovacao-de-lucros-e-dividendos-ate-janeiro-de-2026/) (ADIs 7912 e 7914), levou para 31/01/2026 o prazo de aprovação dos lucros de 2025. O julgamento no plenário foi interrompido em fevereiro de 2026. O portal de processos do STF recusou a consulta: **conferir o andamento antes de publicar**. Proposta: "1º de janeiro de 2026. Ficam fora os lucros apurados até 2025 com distribuição aprovada até 31/12/2025, se forem pagos como previsto na aprovação. Uma decisão provisória do STF estendeu esse prazo até 31/01/2026 e ainda depende do plenário." Para citar o STF como fonte, `stf.jus.br` precisa entrar na lista de domínios de `web/config/rule-changes.ts`.
- **Aviso 5, campo `who`.** O art. 16-A, § 1º, XII, tira da base os dividendos de lucros apurados até 2025 e aprovados no prazo; o texto diz, sem ressalva, que dividendos entram na soma. A lista de exclusões também parecia completa sem ser. Proposta: "Quem somou mais de R$ 600 mil de renda no ano. Dividendos e ganhos em bolsa entram na conta. Ficam fora da base do cálculo, entre outros: dividendos de lucros apurados até 2025 e aprovados no prazo da lei; rendimentos de poupança, LCI, LCA, LIG, CRI e CRA; e rendimentos de FII que cumprem as condições da lei." A mesma decisão do STF mexe nesse prazo.

**Resolvido nos publicados**

- **Aviso 1:** não achamos norma da Receita sobre os 5% até 30/12/2026; o texto não afirma nada sobre a declaração. A nota "O app ainda não acompanha renda fixa" deixou de ser verdade e foi trocada.
- **Aviso 2:** "tende a aparecer aos poucos" continua sendo conclusão nossa, escrita como tendência.
- **Aviso 6:** artigos lidos no site da Receita; a fonte agora é o [link direto da norma](https://normasinternet2.receita.fazenda.gov.br/#/consulta/externa/147709).
- **Aviso 8:** a [lista do Banco Central](https://www.bcb.gov.br/estabilidadefinanceira/autorizabc?modalAberto=spsavs-pedido-fase) entrou nas fontes. "Podem deixar de funcionar" é conclusão nossa, apoiada no art. 91, parágrafo único, da Resolução BCB 520, que inclui contas e transações de pagamento.
- **Avisos 1 e 2, a partir de 01/01/2027:** "hoje isento" e "pagarão" envelhecem na virada do ano. Continuam corretos hoje; trocar pede nova aprovação.

---

## 1. LCI, LCA, CRI, CRA e LIG novos passam a pagar 5% de imposto

- **O que muda:** o rendimento desses títulos, hoje isento para pessoa física, passa a ter 5% de imposto de renda, retido na fonte.
- **Para quem:** pessoas físicas com títulos emitidos **ou** integralizados (pagos ao emissor) a partir de 2027. O que foi emitido **e** integralizado até 31/12/2026 segue a regra antiga, mesmo se for negociado depois.
- **A partir de quando:** 1º de janeiro de 2027.
- **O que fazer:** confira a data de emissão do título, e não só a do seu investimento. Ao comparar com um CDB, use o valor depois do imposto. O app ainda não acompanha renda fixa.
- **Fonte:** [Lei 15.588/2026, arts. 36, 38 e 40, IV](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/L15588.htm) ([cópia no Senado](https://legis.senado.leg.br/norma/44661902/publicacao/44668630))
- **Afeta a carteira:** não dá para saber; o app não guarda renda fixa.
- **Para quem revisa:** a lei só diz que o imposto é definitivo no caso dos fundos. Para a pessoa física, não diz como o valor entra na declaração. O texto não afirma nada sobre isso. Procurar regulamentação da Receita antes de publicar.

## 2. Fundos imobiliários e Fiagros pagarão 5% sobre títulos novos

- **O que muda:** o **fundo** passa a pagar 5% sobre o que recebe de LCI, LCA, CRI, CRA e LIG. O rendimento que o fundo distribui a você continua isento, nas condições que já existiam.
- **Para quem:** quem tem cotas de FII ou Fiagro que investe nesses títulos, como os chamados "fundos de papel". Títulos emitidos e integralizados até 31/12/2026 seguem a regra antiga.
- **A partir de quando:** 1º de janeiro de 2027.
- **O que fazer:** nada a pagar nem a declarar por causa disso. O relatório mensal do fundo mostra quanto ele tem nesses títulos. O efeito tende a aparecer aos poucos, conforme o fundo troca títulos antigos por novos.
- **Fonte:** [Lei 15.588/2026, art. 36, parágrafo único, e art. 38](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/L15588.htm); isenção do cotista: [Lei 11.033/2004, art. 3º, III](https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm)
- **Afeta a carteira:** se a pessoa tem FII. O app não sabe quais fundos têm esses títulos, então diz "pode afetar".
- **Para quem revisa:** a frase "aos poucos" é uma conclusão nossa, não está na lei.

## 3. O imposto sobre JCP subiu de 15% para 17,5%

- **O que muda:** juros sobre capital próprio (JCP), uma das formas de a empresa dividir o lucro, têm desconto de 17,5%. Antes eram 15%.
- **Para quem:** quem recebe JCP de empresas brasileiras.
- **A partir de quando:** pagamentos ou créditos feitos desde 1º de janeiro de 2026, mesmo que anunciados antes.
- **O que fazer:** nada. O desconto acontece antes de o dinheiro cair na conta. De cada R$ 100 anunciados, chegam R$ 82,50.
- **Fonte:** [LC 224/2025, arts. 8º e 14](https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp224.htm); [Lei 9.249/1995, art. 9º, § 2º](https://www.planalto.gov.br/ccivil_03/leis/l9249.htm)
- **Afeta a carteira:** se a pessoa tem ação.
- **Para quem revisa:** há projetos para mudar essa alíquota de novo, como o PL 5855/2026, que propõe aumento. Nenhum foi aprovado, e por isso **não** entram no texto.

## 4. Dividendos acima de R$ 50 mil no mês têm desconto de 10%

- **O que muda:** quando uma mesma empresa paga mais de R$ 50 mil em dividendos a uma mesma pessoa em um mês, há retenção de 10% sobre o **total** pago, não só sobre o excedente.
- **Para quem:** quem passa desse valor, somando todos os pagamentos da mesma empresa no mês. Até R$ 50 mil, não há retenção.
- **A partir de quando:** 1º de janeiro de 2026. Lucros apurados até 2025, com distribuição aprovada até 31/12/2025, ficam fora se forem pagos como previsto na aprovação.
- **O que fazer:** nada no dia do pagamento, porque o desconto é na fonte. Guarde o informe da empresa: o valor retido entra na conta do imposto mínimo anual (aviso 5).
- **Fonte:** [Lei 15.270/2025](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15270.htm), art. 6º-A incluído na Lei 9.250/1995
- **Afeta a carteira:** se a pessoa tem ação. O app não afirma que ela passou do limite.

## 5. Renda acima de R$ 600 mil no ano passa a ter imposto mínimo

- **O que muda:** a declaração passa a calcular um imposto mínimo. Ele sobe aos poucos, de zero até 10%, entre R$ 600 mil e R$ 1,2 milhão de renda no ano. Acima disso, é de 10%. O imposto já pago é descontado na conta, conforme a lei.
- **Para quem:** quem somou mais de R$ 600 mil de renda no ano. Dividendos e ganhos em bolsa entram na soma. Poupança, LCI, LCA, CRI, CRA e os FII que cumprem as condições da lei não entram na base do cálculo.
- **A partir de quando:** na declaração de 2027, sobre o que foi recebido em 2026.
- **O que fazer:** se você está perto desse valor, reúna os informes de 2026, inclusive de rendimentos isentos, e faça a conta no programa oficial da Receita quando ele sair.
- **Fonte:** [Lei 15.270/2025](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15270.htm), art. 16-A incluído na Lei 9.250/1995
- **Afeta a carteira:** o app não sabe a renda da pessoa e não tenta adivinhar.
- **Para quem revisa:** a lista completa de exclusões e descontos é longa. Reler o art. 16-A antes de publicar; é o aviso com mais risco de simplificar demais.

## 6. Cripto fora de corretora brasileira: a declaração mensal agora é a DeCripto

- **O que muda:** a DeCripto substitui a declaração mensal antiga. O limite que obriga a enviar passou de R$ 30 mil para R$ 35 mil em operações no mês.
- **Para quem:** quem soma mais de R$ 35 mil no mês em operações por empresa no exterior, por plataforma descentralizada ou sem intermediário, como entre duas pessoas. Quando a operação é feita por empresa brasileira, quem informa é ela.
- **A partir de quando:** operações feitas desde 1º de julho de 2026.
- **O que fazer:** se você passou do limite, a entrega é pelo e-CAC, até o último dia útil do mês seguinte. O atraso custa R$ 100 por mês à pessoa física. A DeCripto só informa: ela não calcula nem paga imposto.
- **Fonte:** IN RFB 2.291/2025, arts. 5º, 12, 13 e 19 ([busca de normas da Receita](https://normas.receita.fazenda.gov.br/sijut2consulta/consulta.action?termoBusca=criptoativos); [cópia lida](https://www.normaslegais.com.br/legislacao/instrucao-normativa-rfb-2291-2025.htm)); início confirmado em [Perguntas e Respostas IRPF 2026, pergunta 473](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf)
- **Afeta a carteira:** se a pessoa usa o modo cripto, "pode afetar".
- **Para quem revisa:** o site de normas da Receita não abriu no nosso leitor. Abrir no navegador, conferir os quatro artigos e pôr o link direto. O limite antigo, de R$ 30 mil, está em [notícia da Receita de 2023](https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2023/marco/receita-federal-esclarece-sobre-declaracao-de-operacoes-com-criptoativos).

## 7. Enviar cripto para fora da corretora pode levar 24 horas

- **O que muda:** a empresa brasileira precisa esperar 24 horas, contadas da entrada do dinheiro ou da cripto na conta, antes de enviar cripto para carteira própria ou para empresa no exterior.
- **Para quem:** quem envia mais que o equivalente a US$ 10 mil em uma operação ou no mesmo dia. Valores menores também podem esperar, se a empresa vir risco. Ela pode liberar antes, com justificativa.
- **A partir de quando:** 1º de janeiro de 2027.
- **O que fazer:** se você tem data para um envio desses, conte com um dia a mais. A empresa deve avisar sobre a espera e o prazo. É uma análise contra fraude, não um bloqueio definitivo. Terminada a análise, o envio é liberado ou recusado.
- **Fonte:** [Resolução BCB 584/2026](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo=Resolu%C3%A7%C3%A3o%20BCB&numero=584), art. 2º-B incluído na Resolução BCB 142/2021
- **Afeta a carteira:** se a pessoa usa o modo cripto, "pode afetar".

## 8. Bancos e corretoras não podem operar com empresa de cripto sem autorização

- **O que muda:** instituições autorizadas pelo Banco Central ficam proibidas de fazer ou viabilizar operações de cripto com empresas que não têm autorização, salvo exceções da norma.
- **Para quem:** quem usa empresa de cripto que não tem autorização do Banco Central nem está nas exceções. Depósitos e saques por banco brasileiro podem deixar de funcionar.
- **A partir de quando:** 6 de novembro de 2026.
- **O que fazer:** pergunte à sua corretora de cripto qual é a situação dela no Banco Central e confira a resposta no site do BC. Ter pedido autorização não é o mesmo que já estar autorizada.
- **Fonte:** [Resolução BCB 520/2025, art. 91](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo=Resolu%C3%A7%C3%A3o%20BCB&numero=520), com a redação da [Resolução BCB 589/2026](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo=Resolu%C3%A7%C3%A3o%20BCB&numero=589); contexto no [Voto 108/2026](https://normativos.bcb.gov.br/Votos/BCB/2026108/Voto_do_BC_108_2026.pdf)
- **Afeta a carteira:** se a pessoa usa o modo cripto, "pode afetar".
- **Para quem revisa:** o voto diz que o BC publicaria uma lista das empresas em transição. Não a localizamos. Achar o link antes de publicar. "Podem deixar de funcionar" é conclusão nossa.

## 9. Trocar de corretora sem resgatar ficou mais simples

- **O que muda:** o pedido para levar investimentos a outra corretora (portabilidade) pode ser feito na corretora de origem, na de destino ou na depositária. Ações, FII, ETF e BDR guardados na B3 têm prazo máximo de 2 dias úteis; cotas de outros fundos, 9.
- **Para quem:** quem quer mudar de corretora ou juntar investimentos em um só lugar. Corretoras com menos de 200 clientes pessoa física podem não oferecer o pedido digital.
- **A partir de quando:** 2 de janeiro de 2026.
- **O que fazer:** antes de pedir, veja se há operação ainda não liquidada, ativo dado em garantia ou emprestado: isso pode travar a transferência. A corretora de origem deve informar também o histórico, com preço de compra. Confira se ele chegou certo.
- **Fonte:** [Resolução CVM 210, arts. 6º-A, 8º, 9º, 16, 17 e 19](https://conteudo.cvm.gov.br/legislacao/resolucoes/resol210.html); data em [notícia da CVM](https://www.gov.br/cvm/pt-br/assuntos/noticias/2025/cvm-altera-pontualmente-regras-de-portabilidade-e-prorroga-data-de-entrada-em-vigor-para-2026)
- **Afeta a carteira:** se a pessoa tem algum ativo da B3.

---

## Pesquisado e deixado de fora

- **Liquidação em um dia (D+1):** a B3 planeja para [fevereiro de 2028](https://borainvestir.b3.com.br/noticias/mercado/b3-anuncia-projeto-para-reducao-do-ciclo-de-liquidacao-de-acoes-para-d1/). Cedo demais.
- **Alíquota única de 17,5% e fim da isenção de cripto (MP 1.303/2025):** perdeu a validade. Não é regra.
- **Projetos em tramitação:** não viram aviso. A lista está no plano.
