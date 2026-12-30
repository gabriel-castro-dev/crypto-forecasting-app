-- Fase 5: ordens simuladas e preparadas (ADR-0011). Depende de 20261230130000_portfolios.
-- A pessoa lê as próprias linhas por RLS e só escreve pelas funções daqui: o PostgREST é
-- público, então toda regra que protege algo tem de valer nelas, e não só na API.
-- Modelo de ameaças em docs/seguranca/2026-12-30-ordens.md.

-- 1. simulated_accounts: dinheiro fictício, uma conta por mercado (reais na B3, dólar em cripto).
create table public.simulated_accounts (
    portfolio_id    uuid primary key,
    user_id         uuid not null,
    market          text not null check (market in ('b3', 'crypto')),
    initial_balance numeric(16, 2) not null check (initial_balance between 1 and 1000000000),
    -- Custo de cada ordem, em % do valor negociado.
    cost_pct        numeric(6, 4) not null check (cost_pct between 0 and 10),
    created_at      timestamptz not null default now(),
    unique (user_id, market),
    foreign key (portfolio_id, user_id) references public.portfolios (id, user_id) on delete cascade
);

-- 2. orders
--    executor: só os dois desta fase. Os reais entram nas fases 7 e 8, por migration.
--    portfolio_id: nulo só na preparada de quem ainda não tem carteira real.
--    A chave da carteira é "no action": apagar a carteira não apaga o histórico, mas
--    apagar a conta apaga tudo.
create table public.orders (
    id                  uuid primary key default gen_random_uuid(),
    user_id             uuid not null references auth.users (id) on delete cascade,
    portfolio_id        uuid,
    asset_id            integer not null references public.assets (id),
    idempotency_key     uuid not null,
    executor            text not null check (executor in ('simulated', 'prepared')),
    side                text not null check (side in ('buy', 'sell')),
    order_type          text not null check (order_type in ('market', 'limit')),
    quantity            numeric(20, 8) not null check (quantity > 0 and quantity <= 1000000000),
    -- "NaN" é maior que qualquer número: sem a segunda parte, passaria.
    limit_price         numeric(20, 8) check (limit_price > 0 and limit_price < 'NaN'),
    valid_until         date not null,
    -- O que a tela mostrou na confirmação. Referência, nunca preço de execução.
    reference_price     numeric(20, 8) not null
        check (reference_price > 0 and reference_price < 'NaN'),
    estimated_costs     numeric(16, 2) not null check (estimated_costs >= 0),
    state               text not null default 'confirmed' check (state in (
        'draft', 'confirmed', 'pending', 'filled', 'partially_filled', 'handed_off',
        'cancelled', 'rejected', 'expired', 'unknown'
    )),
    reject_reason       text check (reject_reason in (
        'insufficient_balance', 'insufficient_quantity', 'split'
    )),
    confirmed_at        timestamptz not null default now(),
    cancel_requested_at timestamptz,
    -- Preparada que venceu e a pessoa respondeu "não executei".
    answered_at         timestamptz,
    executed_quantity   numeric(20, 8) check (executed_quantity > 0),
    executed_price      numeric(20, 8) check (executed_price > 0),
    executed_costs      numeric(16, 2) check (executed_costs >= 0),
    executed_on         date,
    transaction_id      uuid references public.portfolio_transactions (id) on delete set null,
    unique (user_id, idempotency_key),
    unique (id, user_id),
    foreign key (portfolio_id, user_id) references public.portfolios (id, user_id),
    check (portfolio_id is not null or executor = 'prepared'),
    check ((order_type = 'limit') = (limit_price is not null)),
    check ((state = 'rejected') = (reject_reason is not null)),
    check ((state in ('filled', 'partially_filled')) = (executed_price is not null)),
    check (num_nulls(executed_quantity, executed_price, executed_costs, executed_on) in (0, 4))
);
create index orders_user_idx on public.orders (user_id, confirmed_at desc);
create index orders_portfolio_idx on public.orders (portfolio_id, user_id);
create index orders_asset_idx on public.orders (asset_id);
create index orders_transaction_idx on public.orders (transaction_id);

-- 3. order_events: histórico só de acréscimo, escrito por gatilho.
create table public.order_events (
    id       bigint generated always as identity primary key,
    order_id uuid not null,
    user_id  uuid not null,
    event    text not null,
    at       timestamptz not null default now(),
    foreign key (order_id, user_id) references public.orders (id, user_id) on delete cascade
);
create index order_events_order_idx on public.order_events (order_id, user_id);
create index order_events_user_idx on public.order_events (user_id);

-- 4. trading_limits: para as ordens reais. Sem linha, ou com a chave em false, nada real
--    é enviado. Ninguém escreve aqui ainda: a fase 7 traz a função que liga a chave.
create table public.trading_limits (
    user_id             uuid not null references auth.users (id) on delete cascade,
    market              text not null check (market in ('b3', 'crypto')),
    real_orders_enabled boolean not null default false,
    max_order_amount    numeric(16, 2) not null default 0 check (max_order_amount >= 0),
    max_daily_amount    numeric(16, 2) not null default 0 check (max_daily_amount >= 0),
    updated_at          timestamptz not null default now(),
    primary key (user_id, market)
);

-- 5. RLS e grants: a pessoa só lê, e só o que é dela.
alter table public.simulated_accounts enable row level security;
alter table public.orders             enable row level security;
alter table public.order_events       enable row level security;
alter table public.trading_limits     enable row level security;

create policy "owner_select" on public.simulated_accounts for select to authenticated
    using (user_id = (select auth.uid()));
create policy "owner_select" on public.orders for select to authenticated
    using (user_id = (select auth.uid()));
create policy "owner_select" on public.order_events for select to authenticated
    using (user_id = (select auth.uid()));
create policy "owner_select" on public.trading_limits for select to authenticated
    using (user_id = (select auth.uid()));

revoke all on public.simulated_accounts, public.orders, public.order_events,
    public.trading_limits from anon, authenticated, service_role;
grant select on public.simulated_accounts, public.orders, public.order_events,
    public.trading_limits to authenticated;

-- 6. Carteira simulada: criada só por configure_simulation e alterada só pelo simulador.
create policy "simulated_only_by_function" on public.portfolios
    as restrictive for insert to authenticated with check (kind = 'real');
create policy "simulated_only_by_simulator_insert" on public.portfolio_transactions
    as restrictive for insert to authenticated
    with check (portfolio_id not in (select id from public.portfolios where kind = 'simulated'));
create policy "simulated_only_by_simulator_update" on public.portfolio_transactions
    as restrictive for update to authenticated
    using (portfolio_id not in (select id from public.portfolios where kind = 'simulated'));
create policy "simulated_only_by_simulator_delete" on public.portfolio_transactions
    as restrictive for delete to authenticated
    using (portfolio_id not in (select id from public.portfolios where kind = 'simulated'));

-- Provento e desdobramento lançados pelo simulador.
alter table public.portfolio_transactions
    drop constraint portfolio_transactions_source_check,
    add constraint portfolio_transactions_source_check
        check (source in ('manual', 'b3_movements', 'b3_position', 'order', 'simulation'));

-- 7. Estados: o mapa vale para a pessoa, para o job e para as fases futuras.
create function public.check_order_transition() returns trigger
language plpgsql set search_path = '' as $$
begin
    if new.state is distinct from old.state and not (case old.state
        when 'draft'            then new.state in ('confirmed', 'cancelled')
        when 'confirmed'        then new.state in ('pending', 'handed_off', 'rejected', 'cancelled')
        when 'pending'          then new.state in ('filled', 'partially_filled', 'cancelled',
                                                   'rejected', 'expired', 'unknown')
        when 'partially_filled' then new.state in ('filled', 'cancelled', 'expired', 'unknown')
        when 'unknown'          then new.state in ('pending', 'filled', 'partially_filled',
                                                   'cancelled', 'rejected', 'expired')
        when 'handed_off'       then new.state in ('filled', 'partially_filled', 'cancelled',
                                                   'expired')
        -- Vencida só volta se a pessoa executou na corretora e avisou depois.
        when 'expired'          then old.executor = 'prepared'
                                     and new.state in ('filled', 'partially_filled')
        else false
    end) then
        raise sqlstate 'PT409' using message = 'order_state';
    end if;
    return new;
end $$;
create trigger check_transition before update on public.orders
    for each row execute function public.check_order_transition();

create function public.log_order_event() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
    what text;
begin
    if tg_op = 'INSERT' or new.state is distinct from old.state then
        what := new.state;
    elsif new.cancel_requested_at is distinct from old.cancel_requested_at then
        what := 'cancel_requested';
    elsif new.answered_at is distinct from old.answered_at then
        what := 'not_executed';
    else
        return null;
    end if;
    insert into public.order_events (order_id, user_id, event) values (new.id, new.user_id, what);
    return null;
end $$;
create trigger log_event after insert or update on public.orders
    for each row execute function public.log_order_event();

-- 8. Hoje, no fuso do mercado.
create function public.market_today(p_market text) returns date
language sql stable set search_path = '' as $$
    select (now() at time zone case p_market when 'b3' then 'America/Sao_Paulo' else 'UTC' end)::date
$$;

-- 9. Cria a conta fictícia ou muda o que foi informado. O saldo trava na primeira ordem.
create function public.configure_simulation(
    p_market text, p_initial_balance numeric default null, p_cost_pct numeric default null
) returns public.simulated_accounts
language plpgsql security definer set search_path = '' as $$
declare
    me      uuid := auth.uid();
    account public.simulated_accounts;
    created uuid;
begin
    if me is null then
        raise sqlstate 'PT401' using message = 'not_authenticated';
    end if;
    perform pg_advisory_xact_lock(hashtextextended('orders' || me::text, 0));
    select * into account from public.simulated_accounts
    where user_id = me and market = p_market;
    if not found then
        insert into public.portfolios (user_id, name, kind)
        values (me, case p_market when 'b3' then 'Simulação' else 'Simulação em cripto' end,
                'simulated')
        returning id into created;
        insert into public.simulated_accounts
            (portfolio_id, user_id, market, initial_balance, cost_pct)
        values (created, me, p_market, p_initial_balance, p_cost_pct)
        returning * into account;
        return account;
    end if;
    if p_initial_balance <> account.initial_balance
        and exists (select 1 from public.orders where portfolio_id = account.portfolio_id) then
        raise sqlstate 'PT409' using message = 'simulation_started';
    end if;
    update public.simulated_accounts
    set initial_balance = coalesce(p_initial_balance, initial_balance),
        cost_pct = coalesce(p_cost_pct, cost_pct)
    where portfolio_id = account.portfolio_id
    returning * into account;
    return account;
end $$;

-- 10. Recebe a ordem confirmada na tela. Repetir com a mesma chave devolve a mesma ordem.
create function public.place_order(
    p_idempotency_key uuid, p_executor text, p_market text, p_symbol text, p_side text,
    p_order_type text, p_quantity numeric, p_limit_price numeric, p_valid_until date,
    p_reference_price numeric, p_estimated_costs numeric, p_portfolio_id uuid default null
) returns public.orders
language plpgsql security definer set search_path = '' as $$
declare
    me     uuid := auth.uid();
    today  date := public.market_today(p_market);
    asset  integer;
    target uuid;
    placed public.orders;
begin
    if me is null then
        raise sqlstate 'PT401' using message = 'not_authenticated';
    end if;
    -- Envios simultâneos da mesma pessoa entram em fila.
    perform pg_advisory_xact_lock(hashtextextended('orders' || me::text, 0));

    select id into asset from public.assets where market = p_market and symbol = p_symbol;
    if asset is null and p_market = 'crypto'
        and exists (select 1 from public.klines_1d where symbol = p_symbol) then
        insert into public.assets (market, symbol, name, asset_class, currency, is_active)
        values ('crypto', p_symbol, p_symbol, 'crypto', 'USDT', false)
        on conflict (market, symbol) do update set currency = excluded.currency
        returning id into asset;
    end if;
    if asset is null then
        raise sqlstate 'PT404' using message = 'asset_not_found';
    end if;

    select * into placed from public.orders
    where user_id = me and idempotency_key = p_idempotency_key;
    if found then
        if (placed.executor, placed.asset_id, placed.side, placed.order_type, placed.quantity,
            placed.limit_price, placed.valid_until)
            is distinct from
           (p_executor, asset, p_side, p_order_type, p_quantity, p_limit_price, p_valid_until) then
            raise sqlstate 'PT409' using message = 'idempotency_mismatch';
        end if;
        return placed;
    end if;

    if p_executor = 'simulated' then
        select portfolio_id into target from public.simulated_accounts
        where user_id = me and market = p_market;
        if not found then
            raise sqlstate 'PT409' using message = 'simulation_missing';
        end if;
    elsif p_market = 'crypto' then
        raise sqlstate 'PT409' using message = 'crypto_only_simulated';
    elsif p_portfolio_id is not null then
        select id into target from public.portfolios
        where id = p_portfolio_id and user_id = me and kind = 'real';
        if not found then
            raise sqlstate 'PT404' using message = 'portfolio_not_found';
        end if;
    end if;
    if p_market = 'b3' and p_quantity <> trunc(p_quantity) then
        raise sqlstate 'PT409' using message = 'whole_units';
    end if;
    if p_valid_until is null or p_valid_until not between today and today + 90 then
        raise sqlstate 'PT409' using message = 'order_validity';
    end if;
    if (select count(*) >= 2000 or count(*) filter (where state in ('pending', 'handed_off')) >= 50
        from public.orders where user_id = me) then
        raise sqlstate 'PT409' using message = 'order_limit';
    end if;

    insert into public.orders
        (user_id, portfolio_id, asset_id, idempotency_key, executor, side, order_type, quantity,
         limit_price, valid_until, reference_price, estimated_costs)
    values (me, target, asset, p_idempotency_key, p_executor, p_side, p_order_type, p_quantity,
            p_limit_price, p_valid_until, p_reference_price, p_estimated_costs)
    returning * into placed;
    update public.orders
    set state = case p_executor when 'simulated' then 'pending' else 'handed_off' end
    where id = placed.id
    returning * into placed;
    return placed;
end $$;

-- 11. Uma sessão pode ter aberto entre dois instantes? O banco não conhece os feriados: neles
--     responde sim, e o job, que tem o calendário, decide. A B3 abre às 10h de Brasília
--     (13h UTC, sem horário de verão desde 2019), menos na quarta de cinzas, às 13h.
create function public.session_may_have_opened(p_market text, p_since timestamptz, p_until timestamptz)
returns boolean language sql stable set search_path = '' as $$
    select exists (
        select 1
        from generate_series(date_trunc('day', p_since at time zone 'UTC'),
                             p_until at time zone 'UTC', interval '1 day') as day
        cross join lateral (
            select (day + case p_market when 'b3' then interval '13 hours' else interval '0' end)
                at time zone 'UTC' as opens_at
        ) as session
        where opens_at > p_since and opens_at <= p_until
          and (p_market = 'crypto' or extract(isodow from day) < 6)
    )
$$;

-- 12. Cancela. Na simulada, depois que uma sessão pode ter aberto, vira pedido: senão bastaria
--     olhar o preço da abertura e desistir. O job executa ou cancela.
create function public.cancel_order(p_order_id uuid) returns public.orders
language plpgsql security definer set search_path = '' as $$
declare
    target       public.orders;
    asset_market text;
begin
    select * into target from public.orders
    where id = p_order_id and user_id = auth.uid() for update;
    if not found then
        raise sqlstate 'PT404' using message = 'order_not_found';
    end if;
    if target.state = 'cancelled' or target.cancel_requested_at is not null then
        return target;
    end if;
    if target.state not in ('pending', 'handed_off') then
        raise sqlstate 'PT409' using message = 'order_state';
    end if;
    select market into asset_market from public.assets where id = target.asset_id;
    if target.executor = 'simulated'
        and public.session_may_have_opened(asset_market, target.confirmed_at, now()) then
        update public.orders set cancel_requested_at = now()
        where id = p_order_id returning * into target;
    else
        update public.orders set state = 'cancelled'
        where id = p_order_id returning * into target;
    end if;
    return target;
end $$;

-- 13. Ordem preparada que passou da validade. Chamada antes de cada leitura.
create function public.expire_prepared_orders() returns void
language sql security definer set search_path = '' as $$
    update public.orders set state = 'expired'
    where user_id = auth.uid() and executor = 'prepared' and state = 'handed_off'
      and valid_until < public.market_today('b3')
$$;

-- 14. "Já executei": a ordem e o lançamento na carteira real mudam juntos.
--     p_portfolio_id só vale para ordem criada antes de a pessoa ter carteira.
--     p_imported_id: a linha importada da B3 que já descreve este negócio. O lançamento da
--     ordem fica no lugar dela, com a impressão digital, para o arquivo não a trazer de volta.
create function public.mark_order_executed(
    p_order_id uuid, p_quantity numeric, p_price numeric, p_costs numeric, p_date date,
    p_portfolio_id uuid default null, p_imported_id uuid default null
) returns public.orders
language plpgsql security definer set search_path = '' as $$
declare
    me       uuid := auth.uid();
    target   public.orders;
    entry    uuid;
    imported text;
begin
    select * into target from public.orders
    where id = p_order_id and user_id = me and executor = 'prepared' for update;
    if not found then
        raise sqlstate 'PT404' using message = 'order_not_found';
    end if;
    if (target.executed_quantity, target.executed_price, target.executed_on)
        = (p_quantity, p_price, p_date) then
        return target;  -- o mesmo envio, repetido
    end if;
    if target.state not in ('handed_off', 'expired') then
        raise sqlstate 'PT409' using message = 'order_state';
    end if;
    if p_date is null or p_date > public.market_today('b3')
        or p_date < (target.confirmed_at at time zone 'America/Sao_Paulo')::date then
        raise sqlstate 'PT409' using message = 'execution_date';
    end if;
    if p_quantity <> trunc(p_quantity) then
        raise sqlstate 'PT409' using message = 'whole_units';
    end if;
    target.portfolio_id := coalesce(target.portfolio_id, p_portfolio_id);
    perform 1 from public.portfolios
    where id = target.portfolio_id and user_id = me and kind = 'real';
    if not found then
        raise sqlstate 'PT404' using message = 'portfolio_not_found';
    end if;
    delete from public.portfolio_transactions
    where id = p_imported_id and user_id = me and portfolio_id = target.portfolio_id
      and asset_id = target.asset_id and kind = target.side and source = 'b3_movements'
    returning fingerprint into imported;
    insert into public.portfolio_transactions
        (user_id, portfolio_id, asset_id, kind, trade_date, quantity, price, costs, source,
         matched_fingerprint)
    values (me, target.portfolio_id, target.asset_id, target.side, p_date, p_quantity, p_price,
            p_costs, 'order', imported)
    returning id into entry;
    update public.orders
    set state = case when p_quantity < quantity then 'partially_filled' else 'filled' end,
        portfolio_id = target.portfolio_id, transaction_id = entry,
        executed_quantity = p_quantity, executed_price = p_price, executed_costs = p_costs,
        executed_on = p_date
    where id = p_order_id
    returning * into target;
    return target;
end $$;

-- 15. "Não executei": encerra a pergunta. A vencida continua vencida, e a pessoa ainda pode
--     dizer que executou.
create function public.mark_order_not_executed(p_order_id uuid) returns public.orders
language plpgsql security definer set search_path = '' as $$
declare
    target public.orders;
begin
    select * into target from public.orders
    where id = p_order_id and user_id = auth.uid() and executor = 'prepared' for update;
    if not found then
        raise sqlstate 'PT404' using message = 'order_not_found';
    end if;
    if target.state = 'handed_off' then
        update public.orders set state = 'cancelled'
        where id = p_order_id returning * into target;
    elsif target.state = 'expired' then
        update public.orders set answered_at = coalesce(answered_at, now())
        where id = p_order_id returning * into target;
    elsif target.state <> 'cancelled' then
        raise sqlstate 'PT409' using message = 'order_state';
    end if;
    return target;
end $$;

-- 16. O simulador (service_role). Recebe as carteiras simuladas de um mercado sem saber de
--     quem são, em páginas; valores como texto, para não passar por ponto flutuante.
create function public.simulated_books(p_market text, p_after uuid default null, p_limit integer default 200)
returns jsonb
language sql stable security definer set search_path = '' as $$
    select coalesce(jsonb_agg(jsonb_build_object(
        'portfolio_id', a.portfolio_id,
        'initial_balance', a.initial_balance::text,
        'cost_pct', a.cost_pct::text,
        'transactions', (
            select coalesce(jsonb_agg(jsonb_build_object(
                'id', t.id, 'asset_id', t.asset_id, 'source_symbol', t.source_symbol,
                'kind', t.kind, 'trade_date', t.trade_date, 'quantity', t.quantity::text,
                'price', t.price::text, 'costs', t.costs::text, 'amount', t.amount::text,
                'source', t.source, 'fingerprint', t.fingerprint,
                'matched_fingerprint', t.matched_fingerprint, 'created_at', t.created_at
            )), '[]'::jsonb)
            from public.portfolio_transactions t where t.portfolio_id = a.portfolio_id
        ),
        'orders', (
            select coalesce(jsonb_agg(jsonb_build_object(
                'id', o.id, 'asset_id', o.asset_id, 'symbol', s.symbol, 'side', o.side,
                'order_type', o.order_type, 'quantity', o.quantity::text,
                'limit_price', o.limit_price::text, 'valid_until', o.valid_until,
                'confirmed_at', o.confirmed_at, 'cancel_requested_at', o.cancel_requested_at
            )), '[]'::jsonb)
            from public.orders o join public.assets s on s.id = o.asset_id
            where o.portfolio_id = a.portfolio_id and o.state = 'pending'
        )
    ) order by a.portfolio_id), '[]'::jsonb)
    from (
        select * from public.simulated_accounts
        where market = p_market and (p_after is null or portfolio_id > p_after)
        order by portfolio_id limit p_limit
    ) as a
$$;

-- 17. Fecha uma ordem simulada. Falso: já não estava aguardando, e nada mudou.
create function public.settle_simulated_order(
    p_order_id uuid, p_state text, p_reason text default null,
    p_executed_at timestamptz default null, p_date date default null,
    p_price numeric default null, p_costs numeric default null
) returns boolean
language plpgsql security definer set search_path = '' as $$
declare
    target public.orders;
    entry  uuid;
begin
    select * into target from public.orders
    where id = p_order_id and executor = 'simulated' and state = 'pending' for update;
    if not found then
        return false;
    end if;
    if p_state = 'filled' then
        -- Última barreira contra preço que já era conhecido na confirmação.
        if p_executed_at is null or p_executed_at <= target.confirmed_at or p_executed_at > now() then
            raise exception 'execução fora do período da ordem';
        end if;
        if (target.side = 'buy' and p_price > target.limit_price)
            or (target.side = 'sell' and p_price < target.limit_price) then
            raise exception 'execução pior que o limite da ordem';
        end if;
        insert into public.portfolio_transactions
            (user_id, portfolio_id, asset_id, kind, trade_date, quantity, price, costs, source)
        values (target.user_id, target.portfolio_id, target.asset_id, target.side, p_date,
                target.quantity, p_price, p_costs, 'order')
        returning id into entry;
        update public.orders
        set state = 'filled', transaction_id = entry, executed_quantity = target.quantity,
            executed_price = p_price, executed_costs = p_costs, executed_on = p_date
        where id = p_order_id;
    else
        update public.orders set state = p_state, reject_reason = p_reason where id = p_order_id;
    end if;
    return true;
end $$;

-- 18. Provento ou desdobramento em uma carteira simulada. A impressão digital evita repetir.
create function public.record_simulated_event(
    p_portfolio_id uuid, p_asset_id integer, p_kind text, p_date date, p_quantity numeric,
    p_price numeric, p_amount numeric, p_fingerprint text
) returns boolean
language plpgsql security definer set search_path = '' as $$
declare
    owner_id uuid;
begin
    select user_id into owner_id from public.simulated_accounts where portfolio_id = p_portfolio_id;
    if not found or p_kind in ('buy', 'initial_position', 'adjustment') then
        raise exception 'evento inválido para uma carteira simulada';
    end if;
    insert into public.portfolio_transactions
        (user_id, portfolio_id, asset_id, kind, trade_date, quantity, price, amount, source,
         fingerprint)
    values (owner_id, p_portfolio_id, p_asset_id, p_kind, p_date, p_quantity, p_price, p_amount,
            'simulation', p_fingerprint)
    on conflict (portfolio_id, fingerprint) do nothing;
    return found;
end $$;

-- 19. Ativo com ordem aberta também passa a receber preço, senão ela nunca executaria.
--     No máximo 400 além do universo com previsão, os de mais pessoas primeiro: cada ativo
--     novo grava dez anos de barras, e uma conta sozinha poderia encher o banco e estourar
--     o tempo do job.
create or replace function public.activate_held_assets() returns integer
language plpgsql security definer set search_path = '' as $$
declare
    activated integer;
begin
    update public.assets set is_active = true
    where id in (
        select a.id
        from public.assets a
        join (
            select asset_id, user_id from public.portfolio_transactions
            union
            select asset_id, user_id from public.orders where state in ('pending', 'handed_off')
        ) as wanted on wanted.asset_id = a.id
        where a.market = 'b3' and not a.is_active
        group by a.id
        order by count(*) desc, a.id
        limit greatest(0, 400 - (
            select count(*) from public.assets
            where market = 'b3' and is_active and not forecast_enabled
        ))
    );
    get diagnostics activated = row_count;
    return activated;
end $$;

revoke all on function public.check_order_transition(), public.log_order_event(),
    public.market_today(text), public.session_may_have_opened(text, timestamptz, timestamptz),
    public.configure_simulation(text, numeric, numeric),
    public.place_order(uuid, text, text, text, text, text, numeric, numeric, date, numeric, numeric, uuid),
    public.cancel_order(uuid), public.expire_prepared_orders(),
    public.mark_order_executed(uuid, numeric, numeric, numeric, date, uuid, uuid),
    public.mark_order_not_executed(uuid), public.simulated_books(text, uuid, integer),
    public.settle_simulated_order(uuid, text, text, timestamptz, date, numeric, numeric),
    public.record_simulated_event(uuid, integer, text, date, numeric, numeric, numeric, text)
    from public, anon, authenticated, service_role;
grant execute on function public.configure_simulation(text, numeric, numeric),
    public.place_order(uuid, text, text, text, text, text, numeric, numeric, date, numeric, numeric, uuid),
    public.cancel_order(uuid), public.expire_prepared_orders(),
    public.mark_order_executed(uuid, numeric, numeric, numeric, date, uuid, uuid),
    public.mark_order_not_executed(uuid) to authenticated;
grant execute on function public.simulated_books(text, uuid, integer),
    public.settle_simulated_order(uuid, text, text, timestamptz, date, numeric, numeric),
    public.record_simulated_event(uuid, integer, text, date, numeric, numeric, numeric, text)
    to service_role;
