# ADR-0012 — Hospedagem gratuita até as ordens reais de cripto

Data: 2026-12-28 · Status: aceito · Substitui a escolha do Railway como destino definitivo

## Contexto

O projeto atende poucas dezenas de pessoas e não gera receita. Login, RLS e acesso a dados já dependem do Supabase. O treino precisa de memória por poucos minutos ao dia.

## Decisão

| Peça | Agora | A partir das ordens de cripto (Fase 7) |
|---|---|---|
| Front | Vercel, grátis | igual |
| API | hospedagem grátis de contêiner (Render é a candidata) | Hostinger KVM 1, com IP fixo |
| Banco e login | Supabase Free | igual, enquanto couber em 500 MB |
| Coleta e treino | GitHub Actions, grátis em repositório público | igual |

Valores consultados em 28/12/2026: KVM 1 a R$ 29,99/mês no plano de 24 meses (R$ 719,76 à vista), renovando a R$ 59,99.

## Alternativas descartadas

- KVM 2: só faria sentido com o treino na VPS, e o GitHub Actions oferece 16 GB de RAM sem custo.
- Postgres na VPS: exigiria refazer RLS, login e backups.
- Supabase Pro (US$ 25/mês): fica como saída se o banco passar do limite.

## Consequências

- Na hospedagem grátis a API dorme após 15 minutos e leva cerca de 1 minuto para acordar. A tela precisa tratar essa espera.
- O GitHub desliga agendamentos após 60 dias sem atividade no repositório. Isso já parou a coleta em outubro de 2026.
- O Supabase Free pausa após uma semana sem uso; a coleta diária evita isso enquanto estiver ativa.
- Só a rodada mais recente de Monte Carlo fica guardada.
