# ADR-0011 — Um fluxo de ordem para simulada, preparada e real

Data: 2026-12-28 · Status: aceito

## Contexto

O app terá ordem simulada, ordem preparada (a pessoa executa na corretora) e ordem real em cripto e B3. Fluxos separados fariam a simulada não servir de teste para a real.

## Decisão

Toda ordem é uma **intenção** que passa por rascunho, confirmação e execução. O que muda é só o **executor**: simulado, preparado, Binance ou conector local.

Regras que valem para todos:

- Nada executa sem confirmação da pessoa em uma tela de resumo. Não existe ordem automática.
- Identificador único por ordem; repetir o envio não duplica a ordem.
- Limite por ordem e por dia, definidos pela pessoa.
- Botão que desliga todo envio real.
- Histórico só de acréscimo: eventos não são editados nem apagados pelo fluxo normal.
- Resposta incerta da corretora vira estado **desconhecido** e é conferida; nunca é reenviada às cegas.

## Consequências

- A carteira simulada é separada da real e sempre leva o selo "Simulado".
- Sem tempo real, a ordem simulada executa na próxima abertura disponível, não no preço da tela.
- Apagar a conta remove também o histórico.
