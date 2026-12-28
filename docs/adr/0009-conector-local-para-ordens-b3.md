# ADR-0009 — Ordens na B3 por conector local com MetaTrader 5

Data: 2026-12-28 · Status: aceito, condicionado ao teste técnico

## Contexto

Não encontramos corretora brasileira com API pública de ordens para pessoa física. O caminho acessível é o MetaTrader 5, cujo pacote Python oficial só existe para Windows e conversa com um terminal aberto na mesma máquina. Em um app multiusuário, rodar terminais no servidor exigiria guardar a senha da corretora de cada pessoa.

## Decisão

Um **conector local** de código aberto roda no Windows da pessoa, conversa com o MT5 dela e **abre a conexão para o nosso servidor**. O servidor nunca acessa a máquina e **nunca recebe a senha da corretora**.

- Pareamento por código de uso único; depois, credencial do dispositivo, revogável no perfil.
- O conector só aceita ordens já confirmadas, com validade curta e identificador único.
- Os limites da pessoa são conferidos no servidor **e** no conector.

## Alternativas descartadas

- MT5 no servidor (Windows ou Wine): concentraria senhas de corretora e pediria um terminal por usuário.
- Provedores de roteamento (Cedro, Nelogica): preço sob consulta e dependência de acordo com corretora.

## Consequências

- O PC precisa estar ligado com o MT5 aberto para enviar ordem. A tela precisa mostrar esse estado.
- Ainda não confirmado: quais corretoras permitem ação, ETF, FII e BDR no MT5 e aceitam ordens enviadas por programa. Ver `docs/fases/2026-12-28-teste-mt5.md`.
- Se o teste falhar, a B3 fica em ordem simulada e ordem preparada.
