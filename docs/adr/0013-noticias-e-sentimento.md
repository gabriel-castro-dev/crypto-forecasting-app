# ADR-0013 — Notícias por fontes diretas e sentimento só com teste aprovado

Data: 2026-12-30 · Status: aceito

## Contexto

A Fase 9 quer mostrar notícias, tom dos textos e o que saiu perto de uma variação forte, sem custo. No teste de 30/12/2026, a cobertura por ativo foi baixa (20 ativos citados pelo código em 367 manchetes de um dia) e os modelos prontos em português acertaram 19 de 30 manchetes. Os números e links estão no [plano da fase](../fases/2026-12-30-fase-9-sentimento.md).

## Decisão

1. **Fontes diretas e permitidas.** Documentos oficiais (B3 e CVM) e RSS de veículos sem proibição encontrada. Nenhuma fonte que exija contornar bloqueio ou usar conta pessoal: X e Reddit ficam fora.
2. **Guardar só manchete, link, data e fonte.** O sistema não abre nem copia a matéria.
3. **Sentimento só aparece se passar** em 200 textos rotulados por uma pessoa, com critério fixado antes. Se nenhum modelo passar, o app fica só com notícias.
4. **Modelo local por padrão**, em versão fixa, no GitHub Actions. IA por API só com ganho claro e estabilidade comprovada, e apenas para escolher um rótulo de uma lista fechada.
5. **Job neste repositório**, em `server/app/news/`, com workflow próprio. Conversa com o resto só pelas tabelas.
6. **O tom é informativo.** Não alimenta previsão, sinal nem ordem.

7. **Assunto por regras no título** (30/12/2026), numa lista versionada, e não por IA: a mesma manchete dá sempre a mesma resposta, e dá para explicar cada escolha. O que não cai em nenhum assunto não é guardado.
8. **Opinião de analista tem assunto próprio**, sempre com o nome do jornal, e nunca entra no sino.
9. **"Pode mexer com" vem de uma tabela fixa** de rótulo para classe, setor ou índice, nunca da leitura da manchete.

## Alternativas descartadas

- Google News RSS: maior volume, mas o feed só permite leitor pessoal.
- X pela API oficial: pago por leitura. Por biblioteca não oficial: viola os termos e pode bloquear a conta.
- Serper: cota gratuita de uso único.
- IA gratuita como padrão: os modelos saem do ar sem aviso, o que já ocorreu com dois configurados no projeto.
- Repositório separado: duplicaria cadastro de ativos, chave de escrita e agendamento sem isolar mais do que o workflow já isola. Reavaliar se a coleta virar contínua ou servir a outro produto.

## Consequências

- A maioria dos ativos vai mostrar "dados insuficientes" no tom das notícias. Isso é esperado.
- O sentimento chega semanas depois das notícias, porque depende de coleta e de rótulos feitos à mão.
- As notícias podem chegar com horas de atraso, porque o agendamento do GitHub atrasa.
