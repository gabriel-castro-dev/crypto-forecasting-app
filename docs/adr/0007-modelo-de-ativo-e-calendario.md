# ADR-0007 — Um modelo de ativo para os dois mercados, com calendário de pregão

Data: 2026-12-28 · Status: aceito

## Contexto

Hoje `symbol` é a chave de tudo e significa "par da Binance". O dataset de ML monta um grid de dias corridos (`_build_symbol_frame` em `app/ml/dataset.py`), o que funciona em cripto, que negocia todo dia. Na B3, `shift(h)` em dias corridos cai em fim de semana e feriado e gera alvo vazio.

## Decisão

- Entidade **`assets`**, identificada por `(market, symbol)`, com `market` em `b3 | crypto` e `asset_class` em `stock | etf | fii | bdr | crypto`.
- **Horizonte e janela contam sessões do mercado**, não dias corridos. Cada mercado tem seu calendário; o de cripto é todos os dias.
- `trade_date` da B3 é uma **data** (sem hora). Instantes continuam em UTC no banco e aparecem em horário de Brasília na tela.
- B3 guarda **somente barras diárias**. Indicadores da B3 são calculados a partir delas, sem uma tabela larga de features.
- As tabelas atuais de cripto (`klines_*`, `features_*`, `ticker_*`) **ficam intactas** até a migração ser testada. A leitura unificada vem por adaptador.

## Alternativas descartadas

- Coluna `market` nas tabelas atuais: mistura pares com horário contínuo e ativos com pregão, e mexe em produção sem necessidade.
- Tabelas duplicadas por mercado em todo o domínio: carteira, ordens e previsões teriam dois caminhos para sempre.

## Consequências

- Carteira, ordens, proventos e previsões referenciam `assets.id`, nunca o ticker em texto.
- O banco tinha 225 MB em 26/08/2026, de um limite de 500 MB. Só `features_15m` e `features_1h` somavam 163 MB, então reduzir a retenção delas é a folga natural.
