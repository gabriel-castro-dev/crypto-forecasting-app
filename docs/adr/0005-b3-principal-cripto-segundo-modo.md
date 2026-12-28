# ADR-0005 — B3 como mercado principal, cripto como segundo modo

Data: 2026-12-28 · Status: aceito

## Contexto

O produto nasceu como previsor de criptomoedas. O público que queremos atender investe em bolsa, no longo prazo, e achou a versão atual técnica demais. O app é público, de código aberto, multiusuário e não comercial.

## Decisão

- **B3 é o modo principal**: ações, ETF, FII e BDR desde a primeira fase. Renda fixa fica no roadmap de longo prazo.
- **Cripto continua como segundo modo**, atrás de um seletor Ações/Cripto, e também ganha carteira e ordens.
- O centro do produto passa a ser **a carteira da pessoa**, não o gráfico.
- O app **informa e a pessoa decide**: mostra faixas, comparações e riscos com o motivo; nunca usa "compre" ou "venda" e nunca envia ordem sem confirmação.
- Dados diários. Day trade e tempo real ficam fora.

## Alternativas descartadas

- Abandonar cripto: jogaria fora um pipeline pronto e o caminho mais fácil para validar ordens reais.
- Dois produtos separados: duplicaria login, carteira, ordens e design.

## Consequências

- O nome atual deixa de servir; o novo nome ainda será escolhido e precisa sair antes do design da Fase 2.
- `Design.md` v3 (dark-only, header no topo, narrativa antes dos dados) será substituído por uma v4.
