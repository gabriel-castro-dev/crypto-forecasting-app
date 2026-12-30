# ADR-0014 — Renda fixa na carteira, com a origem do valor sempre dita

Data: 2026-12-30 · Status: aceito

## Contexto

A importação da B3 descartava CDB, LCI, LCA, LIG e Tesouro em silêncio. A Movimentação traz aplicações e resgates, com código, quantidade e preço por unidade, mas **não traz taxa, índice nem vencimento**. A Posição traz índice, vencimento e valor do dia, também sem a taxa. Não há fonte gratuita que diga a taxa de um CDB pelo código.

Renda fixa não tem preço em bolsa, então não cabe no livro de ações: `portfolio_transactions`, `/summary` e a rentabilidade ficam como estão.

## Decisão

1. **Tabelas próprias**: `fixed_income_papers`, `fixed_income_movements` e `fixed_income_reports`, com o mesmo acesso da carteira. A importação grava bolsa e renda fixa em uma transação, e desfazer leva as duas.
2. **O valor de cada papel vem da melhor fonte disponível**, e a API diz qual foi:

| Ordem | Fonte | `basis` | Condição |
|---|---|---|---|
| 1 | Valor da Posição da B3 | `reported` | informado há até 31 dias; depois, vira ponto de partida da estimativa |
| 2 | Taxa informada pela pessoa | `estimated` | % do CDI, CDI + taxa, prefixado ou Selic + taxa |
| 3 | Resgates do **mesmo papel** | `estimated` | todas as condições abaixo |
| 4 | Valor aplicado | `cost` | com o motivo em `cost_reason`, sem rendimento nem imposto |

3. **Resgates do mesmo papel** só valem como fonte quando: há uma única aplicação; quem resgata é o banco (CDB, RDB, LC, LCI, LCA); o ritmo fica entre 50% e 150% do CDI; e os resgates concordam entre si em até 2%. A taxa de um papel **nunca** é usada em outro, nem do mesmo banco.
4. **Primeiro que entra, primeiro que sai** no resgate parcial.
5. **IPCA+ não é estimado.** O IPCA como índice é um trabalho separado. O papel aparece pelo valor da B3 ou pelo aplicado, com `index_not_available`.
6. **Imposto estimado** só quando a regra depende de dados conhecidos; senão, `null`.

## Convenção de cálculo

- % do CDI: produto diário de `1 + taxa do dia × percentual`. A taxa de um dia rende até o dia útil seguinte.
- Prefixado e parcela fixa: `(1 + taxa)^(dias úteis / 252)`. Dia útil é o dia em que o CDI foi publicado.
- O rendimento para no vencimento ou na última taxa conhecida, e `value_date` diz até quando vale.

Fontes: [Caderno de Fórmulas da B3 para CDB](https://www.b3.com.br/data/files/7D/A3/B2/BB/2054A710D25F12A7AC094EA8/CDBs-DIs-DPGE-LAM-LC-LF-LFS-LFSC-LFSN-IECI-RDB.pdf) · [DI acumulado da B3](https://b3.com.br/pt_br/market-data-e-indices/indices/indices-de-segmentos-e-setoriais/di/metodologia-de-calcudo-acumulado-de-di/)

## Quanto a estimativa erra

- **Resgates do mesmo papel:** em um extrato real, usar cada resgate para prever o preço dos seguintes errou no máximo 0,002%, com o CDI quase parado. Se o papel for prefixado e o CDI mudar, o erro cresce, porque a conta supõe papel que acompanha o CDI. Informar a taxa resolve.
- **Selic:** calculada com o CDI, que difere dela em centésimos ao ano. Sem a taxa adicional, ela conta como zero. O Tesouro vendido antes do vencimento tem preço de mercado, que pode ser outro.
- **LIG, CRI, CRA e debênture:** a estimativa segue a taxa contratada, não o preço de venda.
- **Resgate antecipado:** alguns papéis pagam menos que a curva. O app não sabe disso.
- **Papéis pelo valor aplicado:** o total fica abaixo do que a B3 mostra, pelo rendimento deles. A resposta traz essa parte em `totals.at_cost`.

## Imposto

| Papel | Regra usada |
|---|---|
| CDB, RDB, LC, LF, Tesouro | 22,5% até 180 dias, 20% até 360, 17,5% até 720 e 15% depois; IOF nos primeiros 29 dias |
| LCI, LCA, LIG, CRI, CRA | isentos se emitidos e pagos até 31/12/2026; 5% a partir de 01/01/2027 |
| LCD | isenta |
| Debênture | não calculado: o arquivo não separa a incentivada da comum |

A mudança de 2027 está nos arts. 36 a 40 da [Lei 15.588/2026](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/l15588.htm), que não altera a tabela regressiva. LIG, CRI e CRA comprados de 2027 em diante sem data de emissão conhecida ficam sem imposto calculado, porque o papel antigo continua isento.

## Alternativas descartadas

- Usar a taxa de outros papéis do mesmo banco: acertaria muitas vezes, mas mostraria um número inventado quando errasse.
- Supor 100% do CDI: mesmo problema.
- Guardar renda fixa como ativo na tabela `assets`: o cadastro é público, e o código do papel é da pessoa.

## Consequências

- Logo após importar só a Movimentação, vários papéis aparecem pelo valor aplicado. Importar também a Posição, ou informar a taxa, resolve.
- Papel vencido e não resgatado no arquivo continua na lista, marcado com `is_matured`.
