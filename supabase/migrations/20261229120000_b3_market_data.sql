-- Fase 1 (B3): cadastro de ativos, barras diárias, índices de referência e registro
-- das coletas. ADR-0006 (fontes trocáveis) e ADR-0007 (um modelo de ativo).
-- As tabelas de cripto não mudam.
-- Acesso: RLS + authenticated_select; escrita só service_role.

-- 1. assets: um ativo por (mercado, símbolo). Carteira, ordens e previsões vão
--    referenciar assets.id, nunca o ticker em texto.
create table public.assets (
    id               integer generated always as identity primary key,
    market           text not null check (market in ('b3', 'crypto')),
    symbol           text not null check (symbol = upper(symbol)),
    name             text not null,
    asset_class      text not null check (asset_class in ('stock', 'etf', 'fii', 'bdr', 'crypto')),
    sector           text,
    isin             text,
    currency         text not null default 'BRL',
    -- Faz parte do universo com previsão, recalculado por trimestre.
    forecast_enabled boolean not null default false,
    -- Recebe preço todo dia. Quem sai do universo continua sendo atualizado.
    is_active        boolean not null default true,
    created_at       timestamptz not null default now(),
    unique (market, symbol)
);

-- 2. daily_bars: trade_date é a data do pregão, sem hora.
--    close já vem ajustado por desdobramento; adj_close também por proventos.
create table public.daily_bars (
    asset_id   integer not null references public.assets (id),
    trade_date date not null,
    open       double precision not null check (open > 0),
    high       double precision not null check (high > 0),
    low        double precision not null check (low > 0),
    close      double precision not null check (close > 0),
    adj_close  double precision not null check (adj_close > 0),
    volume     bigint not null check (volume >= 0),
    source     text not null,
    primary key (asset_id, trade_date),
    check (high >= low)
);

-- 3. benchmark_values: CDI em % ao dia; IBOV em pontos no fechamento.
create table public.benchmark_values (
    code   text not null check (code in ('CDI', 'IBOV')),
    date   date not null,
    value  double precision not null,
    source text not null,
    primary key (code, date)
);

-- 4. ingestion_runs: uma linha por execução de job. Sem policy de leitura de
--    propósito: as mensagens de erro são internas.
create table public.ingestion_runs (
    id           bigint generated always as identity primary key,
    job          text not null,
    started_at   timestamptz not null,
    finished_at  timestamptz not null,
    rows_written integer not null default 0,
    details      jsonb not null default '{}'::jsonb,
    error        text
);
create index ingestion_runs_job_started_at_idx on public.ingestion_runs (job, started_at desc);

alter table public.assets           enable row level security;
alter table public.daily_bars       enable row level security;
alter table public.benchmark_values enable row level security;
alter table public.ingestion_runs   enable row level security;

create policy "authenticated_select" on public.assets           for select to authenticated using (true);
create policy "authenticated_select" on public.daily_bars       for select to authenticated using (true);
create policy "authenticated_select" on public.benchmark_values for select to authenticated using (true);

-- Grants explícitos: não depender dos privilégios padrão do projeto.
revoke all on public.assets, public.daily_bars, public.benchmark_values, public.ingestion_runs
    from anon, authenticated;
grant select on public.assets, public.daily_bars, public.benchmark_values to authenticated;
grant select, insert, update, delete
    on public.assets, public.daily_bars, public.benchmark_values, public.ingestion_runs
    to service_role;
