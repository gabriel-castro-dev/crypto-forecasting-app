-- Fase 1 (B3), segunda e terceira entregas: proventos, desdobramentos, dias de
-- pregão e CNPJ do emissor.
-- Só acrescenta: nenhuma tabela ou linha existente muda.
-- Acesso: RLS + authenticated_select; escrita só service_role.

-- 1. corporate_events: um provento em dinheiro por linha, valor bruto por ação ou cota.
--    A chave é o próprio provento, não a fonte: o mesmo provento vindo de duas fontes é
--    a mesma linha. Data de pagamento nula = ainda não definida pela empresa.
--    A situação (anunciado ou pago) depende do dia da consulta e é calculada pela API.
create table public.corporate_events (
    id           bigint generated always as identity primary key,
    asset_id     integer not null references public.assets (id),
    event_type   text not null check (
        event_type in ('dividend', 'jcp', 'income', 'amortization', 'capital_return', 'unspecified')
    ),
    amount       numeric(20, 12) not null check (amount > 0),
    record_date  date not null,
    ex_date      date check (ex_date > record_date),
    payment_date date,
    approved_on  date,
    source       text not null,
    -- Aviso de origem na CVM ou no FNET: permite trocar tudo o que uma retificação corrige.
    source_ref   text,
    created_at   timestamptz not null default now(),
    unique nulls not distinct (asset_id, event_type, record_date, payment_date, amount)
);

-- 2. asset_splits: desdobramento, grupamento e bonificação na própria ação ou cota, como a B3
--    lista. ratio: quantas unidades cada uma virou (2 no desdobramento de 1 para 2; 0,1 no
--    grupamento de 10 para 1). ex_date: primeiro pregão com a quantidade nova.
create table public.asset_splits (
    asset_id   integer not null references public.assets (id),
    ex_date    date not null,
    kind       text not null check (kind in ('split', 'reverse_split', 'bonus')),
    ratio      numeric(24, 12) not null check (ratio > 0 and ratio <> 1),
    source     text not null,
    created_at timestamptz not null default now(),
    primary key (asset_id, ex_date)
);

-- 3. market_sessions: dias de pregão, passados e previstos, com o fechamento em UTC.
create table public.market_sessions (
    market       text not null check (market in ('b3', 'crypto')),
    session_date date not null,
    closes_at    timestamptz not null,
    primary key (market, session_date)
);

-- 4. CNPJ da empresa emissora, para ligar documentos da CVM ao ativo. Texto: desde 2026
--    o CNPJ pode ter letras.
alter table public.assets add column cnpj text;

-- 5. /freshness procura o último pregão gravado, sem filtrar por ativo.
create index daily_bars_trade_date_idx on public.daily_bars (trade_date);

alter table public.corporate_events enable row level security;
alter table public.asset_splits     enable row level security;
alter table public.market_sessions  enable row level security;

create policy "authenticated_select" on public.corporate_events for select to authenticated using (true);
create policy "authenticated_select" on public.asset_splits     for select to authenticated using (true);
create policy "authenticated_select" on public.market_sessions  for select to authenticated using (true);

-- Grants explícitos: não depender dos privilégios padrão do projeto.
revoke all on public.corporate_events, public.asset_splits, public.market_sessions from anon, authenticated;
grant select on public.corporate_events, public.asset_splits, public.market_sessions to authenticated;
grant select, insert, update, delete on public.corporate_events, public.asset_splits, public.market_sessions to service_role;
