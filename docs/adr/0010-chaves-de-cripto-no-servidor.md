# ADR-0010 — Chaves de corretora de cripto criptografadas no servidor

Data: 2026-12-28 · Status: aceito

## Contexto

OAuth seria o ideal, mas as opções pesquisadas (Binance, Coinbase, OKX, Bybit) exigem parceria ou aprovação. Sobra a chave de API criada pela própria pessoa.

## Decisão

- Binance primeiro, por adaptador. `ccxt` é a candidata para as demais.
- **Só leitura por padrão.** Permissão de ordem é ativada à parte. **Chave com permissão de saque é recusada.**
- Chave travada no **IP fixo do servidor**.
- Criptografia AES-256-GCM por registro, com a chave mestra fora do banco e versão para rotação.
- O segredo nunca volta para o navegador, nunca aparece em log e só é decifrado no momento do uso.

## Alternativas descartadas

- Guardar só no conector local: mais seguro, mas exigiria um PC ligado até para ver a carteira.
- Guardar no navegador: expõe o segredo a qualquer falha de script na página.

## Consequências

- Uma chave vazada não funciona fora do nosso IP, mas **uma invasão do servidor ainda permitiria enviar ordens** pelas contas com essa permissão. Por isso ela é opcional, tem limite e botão de desligar.
- Exige IP fixo de saída, o que define quando a VPS é contratada (ADR-0012).
- Revisão de segurança é obrigatória antes de liberar ordens reais.
