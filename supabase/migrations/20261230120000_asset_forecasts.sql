-- Fase 4: previsões por ativo e horizonte, e o que aconteceu depois (ADR-0007 e 0008).
-- As tabelas de previsão de cripto (predictions, model_metrics) não mudam.
-- Previsão publicada nunca é alterada: nem os jobs têm UPDATE ou DELETE nestas tabelas.

-- 1. asset_model_versions: o que cada rodada do job usou e como foi avaliado na pesquisa.
create table public.asset_model_versions (
    model_version text primary key,
    market        text not null check (market in ('b3', 'crypto')),
    origin_date   date not null,
    git_sha       text not null,
    -- Decisão por alvo e horizonte, com ganho nos folds e no período final.
    metrics       jsonb not null,
    created_at    timestamptz not null default now()
);

-- 2. asset_forecasts: uma linha por (ativo, pregão de origem, horizonte).
--    Faixa em log-retorno com proventos, para continuar válida depois de um
--    desdobramento ou provento, que reescrevem os preços antigos.
create table public.asset_forecasts (
    id                     bigint generated always as identity primary key,
    asset_id               integer not null references public.assets (id),
    origin_date            date not null,
    horizon_sessions       smallint not null check (horizon_sessions in (5, 21, 63)),
    target_date            date not null,
    origin_close           double precision not null check (origin_close > 0),
    -- Faixa provável (10%, 50% e 90%).
    return_q10             double precision not null,
    return_q50             double precision not null,
    return_q90             double precision not null,
    range_model            text not null,
    range_is_fallback      boolean not null,
    -- Volatilidade anualizada: prevista e a usual do próprio ativo (últimas 252 sessões).
    volatility             double precision not null check (volatility > 0),
    usual_volatility       double precision not null check (usual_volatility > 0),
    -- Posição entre os ativos previstos na mesma data: 0 = mais calmo, 100 = mais arriscado.
    volatility_percentile  smallint not null check (volatility_percentile between 0 and 100),
    volatility_model       text not null,
    volatility_is_fallback boolean not null,
    -- Força relativa ao Ibovespa, só com modelo aprovado: 100 = mais forte da data.
    relative_percentile    smallint check (relative_percentile between 0 and 100),
    relative_model         text,
    model_version          text not null references public.asset_model_versions (model_version),
    created_at             timestamptz not null default now(),
    unique (asset_id, origin_date, horizon_sessions),
    check (target_date > origin_date),
    check (return_q10 <= return_q50 and return_q50 <= return_q90),
    check ((relative_percentile is null) = (relative_model is null))
);
-- Leitura do job de avaliação: previsões vencidas.
create index asset_forecasts_target_date_idx on public.asset_forecasts (target_date);
create index asset_forecasts_model_version_idx on public.asset_forecasts (model_version);

-- 3. asset_forecast_outcomes: o realizado, gravado uma vez, quando a previsão vence.
create table public.asset_forecast_outcomes (
    forecast_id         bigint primary key references public.asset_forecasts (id),
    realized_return     double precision not null,
    realized_volatility double precision not null check (realized_volatility >= 0),
    relative_return     double precision not null,
    in_range            boolean not null,
    evaluated_at        timestamptz not null default now()
);

-- 4. Placar: quantas vezes a faixa acertou. sessions conta os pregões distintos,
--    porque 150 ativos no mesmo dia não são 150 provas independentes.
create view public.asset_forecast_scorecard with (security_invoker = true) as
select a.market,
       f.horizon_sessions,
       count(*)                                    as total,
       count(*) filter (where o.in_range)          as hits,
       count(*) filter (where f.range_is_fallback) as historical,
       count(distinct f.origin_date)               as sessions,
       min(f.origin_date)                          as first_origin,
       max(f.target_date)                          as last_target
from public.asset_forecast_outcomes o
join public.asset_forecasts f on f.id = o.forecast_id
join public.assets a on a.id = f.asset_id
group by a.market, f.horizon_sessions;

-- 5. Acesso: leitura para quem está logado; os jobs só inserem.
alter table public.asset_model_versions    enable row level security;
alter table public.asset_forecasts         enable row level security;
alter table public.asset_forecast_outcomes enable row level security;

create policy "authenticated_select" on public.asset_model_versions
    for select to authenticated using (true);
create policy "authenticated_select" on public.asset_forecasts
    for select to authenticated using (true);
create policy "authenticated_select" on public.asset_forecast_outcomes
    for select to authenticated using (true);

revoke all on public.asset_model_versions, public.asset_forecasts, public.asset_forecast_outcomes,
    public.asset_forecast_scorecard from anon, authenticated, service_role;
grant select on public.asset_model_versions, public.asset_forecasts, public.asset_forecast_outcomes,
    public.asset_forecast_scorecard to authenticated, service_role;
grant insert on public.asset_model_versions, public.asset_forecasts, public.asset_forecast_outcomes
    to service_role;
