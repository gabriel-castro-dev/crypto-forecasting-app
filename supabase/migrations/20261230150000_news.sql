-- Fase 9: notícias e documentos oficiais (ADR-0013). Só acrescenta: nenhuma tabela existente
-- muda. Guarda só manchete, link, data e fonte.
-- Acesso: RLS + authenticated_select; escrita só service_role.
--
-- Sem estas tabelas, só as rotas de notícias respondem 503, e o job avisa e termina.

-- 1. news_items: uma linha por link. O job apaga o que passa de 90 dias.
create table public.news_items (
    id           bigint generated always as identity primary key,
    source       text not null,
    kind         text not null check (kind in ('news', 'filing')),
    filing_type  text check (filing_type in ('material_fact', 'notice', 'other')),
    market       text not null check (market in ('b3', 'crypto')),
    title        text not null check (length(title) between 1 and 300),
    url          text not null unique check (url like 'https://%' and length(url) <= 1000),
    published_at timestamptz not null,
    -- Falso: a fonte só informa o dia, e published_at é a meia-noite de Brasília dele.
    time_known   boolean not null default true,
    fetched_at   timestamptz not null default now(),
    check ((kind = 'filing') = (filing_type is not null))
);
create index news_items_published_at_idx on public.news_items (published_at desc, id desc);

-- 2. news_item_assets: de quais ativos o texto fala. Por (mercado, símbolo), e não por
--    assets.id, porque os ativos de cripto ainda não estão em assets (ADR-0007).
create table public.news_item_assets (
    news_item_id bigint not null references public.news_items (id) on delete cascade,
    market       text not null check (market in ('b3', 'crypto')),
    symbol       text not null,
    matched_by   text not null check (matched_by in ('symbol', 'root', 'cnpj', 'name')),
    primary key (news_item_id, market, symbol)
);
create index news_item_assets_asset_idx on public.news_item_assets (market, symbol, news_item_id);

-- 3. news_sources: situação de cada fonte. ingestion_runs não serve à API, porque as
--    mensagens de erro dela são internas.
create table public.news_sources (
    source               text primary key,
    last_success_at      timestamptz,
    consecutive_failures integer not null default 0 check (consecutive_failures >= 0)
);

alter table public.news_items       enable row level security;
alter table public.news_item_assets enable row level security;
alter table public.news_sources     enable row level security;

create policy "authenticated_select" on public.news_items       for select to authenticated using (true);
create policy "authenticated_select" on public.news_item_assets for select to authenticated using (true);
create policy "authenticated_select" on public.news_sources     for select to authenticated using (true);

-- Grants explícitos: não depender dos privilégios padrão do projeto.
revoke all on public.news_items, public.news_item_assets, public.news_sources from anon, authenticated;
grant select on public.news_items, public.news_item_assets, public.news_sources to authenticated;
grant select, insert, update, delete
    on public.news_items, public.news_item_assets, public.news_sources to service_role;
