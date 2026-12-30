-- Fase 3: carteira. Primeiras tabelas em que a pessoa escreve.
-- Acesso: RLS por auth.uid() em todas as operações. user_id nunca é aceito de quem
-- escreve: vem do token. Modelo de ameaças em docs/seguranca/2026-12-30-carteira.md.

-- 1. portfolios
create table public.portfolios (
    id         uuid primary key default gen_random_uuid(),
    user_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
    name       text not null check (char_length(name) between 1 and 60),
    kind       text not null default 'real' check (kind in ('real', 'simulated')),
    created_at timestamptz not null default now(),
    unique (user_id, kind, name),
    -- Alvo das chaves compostas: prende cada linha filha ao dono da carteira.
    unique (id, user_id)
);

-- 2. import_batches: uma linha por importação. Sem nome de arquivo nem corretora.
create table public.import_batches (
    id            uuid primary key default gen_random_uuid(),
    user_id       uuid not null default auth.uid(),
    portfolio_id  uuid not null,
    reports       text[] not null check (reports <@ array['movements', 'position']),
    accepted      integer not null check (accepted >= 0),
    rejected      integer not null check (rejected >= 0),
    -- Períodos cobertos pela Movimentação, [["início", "fim"], ...], e data da Posição.
    periods       jsonb not null default '[]'
        check (jsonb_typeof(periods) = 'array' and pg_column_size(periods) < 1000),
    snapshot_date date,
    created_at    timestamptz not null default now(),
    unique (id, portfolio_id, user_id),
    foreign key (portfolio_id, user_id) references public.portfolios (id, user_id) on delete cascade
);
create index import_batches_portfolio_idx on public.import_batches (portfolio_id, user_id);

-- 3. portfolio_transactions
--    quantity: unidades do lançamento. Em split, as unidades creditadas; em reverse_split,
--    o total depois do grupamento; em adjustment, pode ser negativa.
--    price: por unidade, em moeda do ativo. amount: dinheiro recebido, já líquido (proventos).
--    asset_id nulo: código ainda não reconhecido, que a pessoa resolve depois.
create table public.portfolio_transactions (
    id                  uuid primary key default gen_random_uuid(),
    user_id             uuid not null default auth.uid(),
    portfolio_id        uuid not null,
    asset_id            integer references public.assets (id),
    source_symbol       text check (source_symbol ~ '^[A-Z0-9]{5,7}$'),
    kind                text not null check (kind in (
        'buy', 'sell', 'initial_position', 'adjustment', 'split', 'reverse_split', 'bonus',
        'dividend', 'jcp', 'income', 'amortization', 'reimbursement'
    )),
    trade_date          date not null check (trade_date >= '1990-01-01'),
    quantity            numeric(20, 8) not null,
    price               numeric(20, 8) check (price >= 0),
    costs               numeric(16, 2) not null default 0 check (costs >= 0),
    amount              numeric(20, 2) check (amount >= 0),
    source              text not null default 'manual'
        check (source in ('manual', 'b3_movements', 'b3_position', 'order')),
    -- Linha do arquivo que criou este lançamento.
    fingerprint         text check (fingerprint ~ '^[0-9a-f]{64}$'),
    -- Linha do arquivo que descreve o mesmo negócio lançado à mão ou por uma ordem.
    matched_fingerprint text check (matched_fingerprint ~ '^[0-9a-f]{64}$'),
    import_batch_id     uuid,
    -- Enviada pelo site com cada lançamento novo: repetir o envio não grava duas vezes.
    idempotency_key     uuid,
    created_at          timestamptz not null default now(),
    unique (portfolio_id, fingerprint),
    unique (portfolio_id, idempotency_key),
    foreign key (portfolio_id, user_id)
        references public.portfolios (id, user_id) on delete cascade,
    foreign key (import_batch_id, portfolio_id, user_id)
        references public.import_batches (id, portfolio_id, user_id) on delete cascade,
    check (asset_id is not null or source_symbol is not null),
    check (quantity > 0 or (kind = 'adjustment' and quantity < 0)),
    check (kind not in ('buy', 'sell') or price is not null),
    check (kind not in ('dividend', 'jcp', 'income', 'amortization', 'reimbursement')
        or amount is not null)
);
create index portfolio_transactions_portfolio_idx
    on public.portfolio_transactions (portfolio_id, trade_date);
create index portfolio_transactions_user_idx on public.portfolio_transactions (user_id);
create index portfolio_transactions_asset_idx on public.portfolio_transactions (asset_id);
create index portfolio_transactions_batch_idx on public.portfolio_transactions (import_batch_id);

-- 4. portfolio_snapshots: quantidades informadas pela B3, para conferência.
create table public.portfolio_snapshots (
    import_batch_id uuid not null,
    user_id         uuid not null default auth.uid(),
    portfolio_id    uuid not null,
    source_symbol   text not null check (source_symbol ~ '^[A-Z0-9]{5,7}$'),
    asset_id        integer references public.assets (id),
    quantity        numeric(20, 8) not null check (quantity >= 0),
    primary key (import_batch_id, source_symbol),
    foreign key (import_batch_id, portfolio_id, user_id)
        references public.import_batches (id, portfolio_id, user_id) on delete cascade
);
create index portfolio_snapshots_user_idx on public.portfolio_snapshots (user_id);

-- 5. RLS e grants. (select auth.uid()) é avaliado uma vez por consulta, não por linha.
alter table public.portfolios             enable row level security;
alter table public.import_batches         enable row level security;
alter table public.portfolio_transactions enable row level security;
alter table public.portfolio_snapshots    enable row level security;

create policy "owner_all" on public.portfolios for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy "owner_all" on public.import_batches for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy "owner_all" on public.portfolio_transactions for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy "owner_all" on public.portfolio_snapshots for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

revoke all on public.portfolios, public.import_batches, public.portfolio_transactions,
    public.portfolio_snapshots from anon, authenticated, service_role;

grant select, delete, insert (name, kind), update (name) on public.portfolios to authenticated;
grant select, delete,
    insert (portfolio_id, reports, accepted, rejected, periods, snapshot_date)
    on public.import_batches to authenticated;
grant select, delete,
    insert (portfolio_id, asset_id, source_symbol, kind, trade_date, quantity, price, costs,
            amount, source, fingerprint, matched_fingerprint, import_batch_id, idempotency_key),
    update (asset_id, kind, trade_date, quantity, price, costs, matched_fingerprint)
    on public.portfolio_transactions to authenticated;
grant select, insert (import_batch_id, portfolio_id, source_symbol, asset_id, quantity),
    update (asset_id)
    on public.portfolio_snapshots to authenticated;

-- 6. Limites por pessoa. O PostgREST é público: sem isto, uma conta sozinha poderia encher
--    o banco. O código PTxxx vira o status HTTP da resposta.
create function public.enforce_portfolio_limits() returns trigger
language plpgsql set search_path = '' as $$
declare
    max_rows constant integer := tg_argv[0]::integer;
    total    integer;
begin
    execute format('select count(*) from public.%I where user_id = $1', tg_table_name)
        into total using (select auth.uid());
    if total > max_rows then
        raise sqlstate 'PT409' using message = 'portfolio_limit';
    end if;
    return null;
end $$;

create trigger limit_rows after insert on public.portfolios
    for each statement execute function public.enforce_portfolio_limits(20);
create trigger limit_rows after insert on public.import_batches
    for each statement execute function public.enforce_portfolio_limits(500);
create trigger limit_rows after insert on public.portfolio_transactions
    for each statement execute function public.enforce_portfolio_limits(30000);
create trigger limit_rows after insert on public.portfolio_snapshots
    for each statement execute function public.enforce_portfolio_limits(30000);

-- 7. Importação em uma transação, com o RLS e os grants de quem chama.
create function public.import_into_portfolio(
    p_portfolio_id uuid, p_batch jsonb, p_transactions jsonb, p_matches jsonb, p_snapshot jsonb
) returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
    batch    uuid;
    imported integer;
begin
    perform 1 from public.portfolios where id = p_portfolio_id;
    if not found then
        raise sqlstate 'PT404' using message = 'portfolio_not_found';
    end if;
    -- Duas importações ao mesmo tempo na mesma carteira entram em fila.
    perform pg_advisory_xact_lock(hashtextextended(p_portfolio_id::text, 0));

    insert into public.import_batches
        (portfolio_id, reports, accepted, rejected, periods, snapshot_date)
    select p_portfolio_id, b.reports, b.accepted, b.rejected, b.periods, b.snapshot_date
    from jsonb_to_record(p_batch) as b (
        reports text[], accepted integer, rejected integer, periods jsonb, snapshot_date date
    )
    returning id into batch;

    insert into public.portfolio_transactions
        (portfolio_id, import_batch_id, asset_id, source_symbol, kind, trade_date, quantity,
         price, amount, source, fingerprint)
    select p_portfolio_id, batch, t.asset_id, t.source_symbol, t.kind, t.trade_date, t.quantity,
           t.price, t.amount, t.source, t.fingerprint
    from jsonb_to_recordset(p_transactions) as t (
        asset_id integer, source_symbol text, kind text, trade_date date, quantity numeric,
        price numeric, amount numeric, source text, fingerprint text
    )
    on conflict (portfolio_id, fingerprint) do nothing;
    get diagnostics imported = row_count;

    update public.portfolio_transactions as t
    set matched_fingerprint = m.fingerprint
    from jsonb_to_recordset(p_matches) as m (id uuid, fingerprint text)
    where t.id = m.id and t.portfolio_id = p_portfolio_id;

    insert into public.portfolio_snapshots
        (import_batch_id, portfolio_id, source_symbol, asset_id, quantity)
    select batch, p_portfolio_id, s.source_symbol, s.asset_id, s.quantity
    from jsonb_to_recordset(p_snapshot) as s (
        source_symbol text, asset_id integer, quantity numeric
    );

    return jsonb_build_object('batch_id', batch, 'imported', imported);
end $$;

-- 8. Fechamentos de vários ativos em uma resposta: por linha seriam dezenas de páginas.
--    {asset_id: [[data, close, adj_close], ...]}, da data mais antiga para a mais nova.
create function public.asset_closes(p_asset_ids integer[], p_start date) returns jsonb
language sql stable security invoker set search_path = '' as $$
    select coalesce(jsonb_object_agg(asset_id, closes), '{}'::jsonb)
    from (
        select asset_id,
               jsonb_agg(jsonb_build_array(trade_date, close, adj_close) order by trade_date)
                   as closes
        from public.daily_bars
        where asset_id = any (p_asset_ids) and trade_date >= p_start
        group by asset_id
    ) as series
$$;

-- 9. A pessoa apaga a própria conta. Sem parâmetro de propósito: não há como indicar outra.
--    As linhas dela saem por on delete cascade.
create function public.delete_own_account() returns void
language plpgsql security definer set search_path = '' as $$
begin
    if auth.uid() is null then
        raise sqlstate 'PT401' using message = 'not_authenticated';
    end if;
    delete from auth.users where id = auth.uid();
end $$;

-- 10. Ativo que entrou em alguma carteira passa a receber preço. Devolve só a contagem.
create function public.activate_held_assets() returns integer
language plpgsql security definer set search_path = '' as $$
declare
    activated integer;
begin
    update public.assets set is_active = true
    where not is_active
      and id in (select asset_id from public.portfolio_transactions where asset_id is not null);
    get diagnostics activated = row_count;
    return activated;
end $$;

revoke all on function public.enforce_portfolio_limits(), public.delete_own_account(),
    public.activate_held_assets(), public.asset_closes(integer[], date),
    public.import_into_portfolio(uuid, jsonb, jsonb, jsonb, jsonb)
    from public, anon, authenticated, service_role;
grant execute on function public.delete_own_account(), public.asset_closes(integer[], date),
    public.import_into_portfolio(uuid, jsonb, jsonb, jsonb, jsonb) to authenticated;
grant execute on function public.activate_held_assets() to service_role;
