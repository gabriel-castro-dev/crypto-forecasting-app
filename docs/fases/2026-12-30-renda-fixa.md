# Renda fixa na carteira

ADR: [0014](../adr/0014-renda-fixa-na-carteira.md) · Complementa a [fase 3](2026-12-28-fase-3-carteira.md)

## Objetivo

A pessoa importa o arquivo da B3 e vê também CDB, LCI, LCA, LIG e Tesouro, com o valor de cada papel e de onde ele veio.

## Entregue (30/12/2026)

- [x] Migration `20261230180000_fixed_income.sql`: papéis, movimentos e valores informados, com RLS, limites e exclusão em cascata.
- [x] Leitura da Movimentação e das abas "Renda Fixa" e "Tesouro Direto" da Posição.
- [x] Reimportar não duplica. Quem já importou a bolsa ganha a renda fixa com o mesmo arquivo.
- [x] Conferência da importação lista a renda fixa e o motivo de cada linha que ficou de fora.
- [x] `GET /portfolios/{id}/fixed-income`, mais lançar, corrigir e apagar papéis e movimentos.
- [x] Exportação e exclusão da conta incluem a renda fixa.
- [x] Telas: lista e ficha na Carteira, taxas (`/carteira/taxas`), lançar papel, resgate e juros à mão.
- [x] Sem a migration, só a rota nova responde 503; a importação da bolsa continua e avisa.

## Formato do arquivo

A Movimentação foi conferida com um arquivo real em 30/12/2026: colunas, datas de liquidação e quantidades bateram com o relatório de Negociação. O que a renda fixa tem de próprio:

- `APLICAÇÃO` entra como crédito; `RESGATE ANTECIPADO`, com ou sem `/` no fim, como débito.
- LIG usa `COMPRA / VENDA` nos dois sentidos.
- O produto é `CDB - CÓDIGO` na aplicação e `CDB - CÓDIGO - EMISSOR` no resgate.
- O preço por unidade começa em 0,01 ou em 1, conforme o banco. O app usa a proporção, nunca o número em si.

Ainda sem arquivo real: **Posição** e **Tesouro**. O formato veio de [invest-br](https://github.com/blahxjr/invest-br/tree/main/docs/exemplos), [treasury](https://github.com/knuppe/treasury/tree/main/crates/treasury-core/src/import/b3) e [prumo](https://github.com/slipalison/prumo/blob/main/docs/importacao-b3.md).

## Falta

- [ ] Conferir a Posição e o Tesouro com arquivos reais.
- [ ] IPCA+ estimado, quando o IPCA existir como índice.
- [ ] Amortização e incorporação de juros: hoje aparecem como linha não lida.
