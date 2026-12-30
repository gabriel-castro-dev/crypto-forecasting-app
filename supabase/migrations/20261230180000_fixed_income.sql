-- Renda fixa na carteira: CDB, LCI, LCA, LIG, Tesouro e outros papéis sem código de bolsa.
-- Decisões em docs/adr/0014-renda-fixa-na-carteira.md.
-- Acesso: o mesmo de 20261230130000_portfolios.sql. user_id vem do token, nunca de quem escreve.

-- 1. fixed_income_papers: o papel e as condições dele.
--    code: código do papel na B3, nome do título do Tesouro ou MANUAL-... quando a pessoa
--    não informou. rate: % do CDI em 'cdi'; % ao ano nos demais índices.
create table public.fixed_income_papers (
    id            uuid primary key default gen_random_uuid(),
    user_id       uuid not null default auth.uid(),
    portfolio_id  uuid not null,
    code          text not null check (code ~ '^[A-Z0-9][A-Z0-9 +./-]{2,59}$'),
    kind          text not null check (kind in (
        'cdb', 'rdb', 'lc', 'lci', 'lca', 'lcd', 'lig', 'lf', 'cri', 'cra', 'debenture',
        'treasury', 'other'
    )),
    issuer        text check (char_length(issuer) between 1 and 120),
    indexer       text check (indexer in ('cdi', 'cdi_plus', 'prefixed', 'selic', 'ipca', 'other')),
    rate          numeric(9, 4) check (rate between -20 and 500),
    issued_on     date check (issued_on >= '1990-01-01'),
    maturity_date date check (maturity_date between '1990-01-01' and '2100-12-31'),
    liquidity     text check (liquidity in ('daily', 'at_maturity')),
    created_at    timestamptz not null default now(),
    unique (portfolio_id, code),
    unique (id, portfolio_id, user_id),
    foreign key (portfolio_id, user_id)
        references public.portfolios (id, user_id) on delete cascade,
    check (rate is null or indexer is not null)
);
create index fixed_income_papers_user_idx on public.fixed_income_papers (user_id);

-- 2. fixed_income_movements
--    opening: "tenho este papel", vindo da Posição, sem a história. amount: dinheiro que
--    entrou no papel ou saiu dele, bruto; nulo só em opening sem valor aplicado conhecido.
create table public.fixed_income_movements (
    id              uuid primary key default gen_random_uuid(),
    user_id         uuid not null default auth.uid(),
    portfolio_id    uuid not null,
    paper_id        uuid not null,
    kind            text not null check (kind in (
        'application', 'opening', 'redemption', 'sale', 'interest'
    )),
    movement_date   date not null check (movement_date >= '1990-01-01'),
    quantity        numeric(20, 8) not null check (quantity >= 0),
    unit_price      numeric(20, 8) check (unit_price >= 0),
    amount          numeric(20, 2) check (amount >= 0),
    source          text not null default 'manual'
        check (source in ('manual', 'b3_movements', 'b3_position')),
    -- Linha do arquivo que criou este movimento, ou que descreve o que a pessoa lançou à mão.
    fingerprint     text check (fingerprint ~ '^[0-9a-f]{64}$'),
    import_batch_id uuid,
    idempotency_key uuid,
    created_at      timestamptz not null default now(),
    unique (portfolio_id, fingerprint),
    unique (portfolio_id, idempotency_key),
    foreign key (paper_id, portfolio_id, user_id)
        references public.fixed_income_papers (id, portfolio_id, user_id) on delete cascade,
    foreign key (import_batch_id, portfolio_id, user_id)
        references public.import_batches (id, portfolio_id, user_id) on delete cascade,
    check (quantity > 0 or kind = 'interest'),
    check (amount is not null or kind = 'opening')
);
create index fixed_income_movements_paper_idx
    on public.fixed_income_movements (paper_id, portfolio_id, user_id);
create index fixed_income_movements_user_idx on public.fixed_income_movements (user_id);
create index fixed_income_movements_batch_idx on public.fixed_income_movements (import_batch_id);

-- 3. fixed_income_reports: quantidade e valor bruto informados pela B3 na Posição.
create table public.fixed_income_reports (
    import_batch_id uuid not null,
    paper_id        uuid not null,
    user_id         uuid not null default auth.uid(),
    portfolio_id    uuid not null,
    reported_on     date not null,
    quantity        numeric(20, 8) not null check (quantity > 0),
    value           numeric(20, 2) not null check (value >= 0),
    primary key (import_batch_id, paper_id),
    foreign key (paper_id, portfolio_id, user_id)
        references public.fixed_income_papers (id, portfolio_id, user_id) on delete cascade,
    foreign key (import_batch_id, portfolio_id, user_id)
        references public.import_batches (id, portfolio_id, user_id) on delete cascade
);
create index fixed_income_reports_paper_idx
    on public.fixed_income_reports (paper_id, portfolio_id, user_id);
create index fixed_income_reports_user_idx on public.fixed_income_reports (user_id);

-- 4. RLS, grants e limites por pessoa
alter table public.fixed_income_papers    enable row level security;
alter table public.fixed_income_movements enable row level security;
alter table public.fixed_income_reports   enable row level security;

create policy "owner_all" on public.fixed_income_papers for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy "owner_all" on public.fixed_income_movements for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy "owner_all" on public.fixed_income_reports for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

revoke all on public.fixed_income_papers, public.fixed_income_movements,
    public.fixed_income_reports from anon, authenticated, service_role;

grant select, delete,
    insert (portfolio_id, code, kind, issuer, indexer, rate, issued_on, maturity_date, liquidity),
    update (kind, issuer, indexer, rate, issued_on, maturity_date, liquidity)
    on public.fixed_income_papers to authenticated;
grant select, delete,
    insert (portfolio_id, paper_id, kind, movement_date, quantity, unit_price, amount, source,
            fingerprint, import_batch_id, idempotency_key),
    update (kind, movement_date, quantity, unit_price, amount, fingerprint)
    on public.fixed_income_movements to authenticated;
grant select, insert (import_batch_id, paper_id, portfolio_id, reported_on, quantity, value)
    on public.fixed_income_reports to authenticated;

create trigger limit_rows after insert on public.fixed_income_papers
    for each statement execute function public.enforce_portfolio_limits(5000);
create trigger limit_rows after insert on public.fixed_income_movements
    for each statement execute function public.enforce_portfolio_limits(30000);
create trigger limit_rows after insert on public.fixed_income_reports
    for each statement execute function public.enforce_portfolio_limits(30000);

-- 5. Papel sem movimento nem valor informado some junto: desfazer uma importação não deixa
--    papel vazio, e o papel que outra importação também usa continua.
create function public.drop_empty_fixed_income() returns trigger
language plpgsql set search_path = '' as $$
begin
    delete from public.fixed_income_papers as p
    where p.id in (select paper_id from gone)
      and not exists (select 1 from public.fixed_income_movements where paper_id = p.id)
      and not exists (select 1 from public.fixed_income_reports where paper_id = p.id);
    return null;
end $$;

create trigger drop_empty after delete on public.fixed_income_movements
    referencing old table as gone
    for each statement execute function public.drop_empty_fixed_income();
create trigger drop_empty after delete on public.fixed_income_reports
    referencing old table as gone
    for each statement execute function public.drop_empty_fixed_income();

-- 6. Importação da bolsa e da renda fixa em uma transação só, com o RLS de quem chama.
create function public.import_b3_reports(
    p_portfolio_id uuid, p_batch jsonb, p_transactions jsonb, p_matches jsonb, p_snapshot jsonb,
    p_fixed_income jsonb
) returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
    result   jsonb;
    batch    uuid;
    imported integer;
begin
    result := public.import_into_portfolio(
        p_portfolio_id, p_batch, p_transactions, p_matches, p_snapshot
    );
    batch := (result ->> 'batch_id')::uuid;

    -- O que a pessoa já informou sobre o papel vale mais que o arquivo.
    insert into public.fixed_income_papers as p
        (portfolio_id, code, kind, issuer, indexer, issued_on, maturity_date)
    select p_portfolio_id, n.code, n.kind, n.issuer, n.indexer, n.issued_on, n.maturity_date
    from jsonb_to_recordset(p_fixed_income -> 'papers') as n (
        code text, kind text, issuer text, indexer text, issued_on date, maturity_date date
    )
    on conflict (portfolio_id, code) do update set
        issuer        = coalesce(p.issuer, excluded.issuer),
        indexer       = coalesce(p.indexer, excluded.indexer),
        issued_on     = coalesce(p.issued_on, excluded.issued_on),
        maturity_date = coalesce(p.maturity_date, excluded.maturity_date);

    insert into public.fixed_income_movements
        (portfolio_id, paper_id, import_batch_id, kind, movement_date, quantity, unit_price,
         amount, source, fingerprint)
    select p_portfolio_id, p.id, batch, m.kind, m.movement_date, m.quantity, m.unit_price,
           m.amount, m.source, m.fingerprint
    from jsonb_to_recordset(p_fixed_income -> 'movements') as m (
        code text, kind text, movement_date date, quantity numeric, unit_price numeric,
        amount numeric, source text, fingerprint text
    )
    join public.fixed_income_papers as p on p.portfolio_id = p_portfolio_id and p.code = m.code
    on conflict (portfolio_id, fingerprint) do nothing;
    get diagnostics imported = row_count;

    update public.fixed_income_movements as t
    set fingerprint = m.fingerprint
    from jsonb_to_recordset(p_fixed_income -> 'matches') as m (id uuid, fingerprint text)
    where t.id = m.id and t.portfolio_id = p_portfolio_id and t.fingerprint is null;

    insert into public.fixed_income_reports
        (import_batch_id, paper_id, portfolio_id, reported_on, quantity, value)
    select batch, p.id, p_portfolio_id, r.reported_on, r.quantity, r.value
    from jsonb_to_recordset(p_fixed_income -> 'reports') as r (
        code text, reported_on date, quantity numeric, value numeric
    )
    join public.fixed_income_papers as p on p.portfolio_id = p_portfolio_id and p.code = r.code;

    return result || jsonb_build_object('fixed_income', imported);
end $$;

-- 7. Papel lançado à mão, com a primeira aplicação. Devolve o id do papel; repetir o envio
--    com a mesma idempotency_key devolve o mesmo papel.
create function public.add_fixed_income(p_portfolio_id uuid, p_paper jsonb, p_movement jsonb)
returns uuid
language plpgsql security invoker set search_path = '' as $$
declare
    paper uuid;
begin
    perform 1 from public.portfolios where id = p_portfolio_id;
    if not found then
        raise sqlstate 'PT404' using message = 'portfolio_not_found';
    end if;
    perform pg_advisory_xact_lock(hashtextextended(p_portfolio_id::text, 0));

    select paper_id into paper from public.fixed_income_movements
    where portfolio_id = p_portfolio_id
      and idempotency_key = (p_movement ->> 'idempotency_key')::uuid;
    if found then
        return paper;
    end if;

    insert into public.fixed_income_papers
        (portfolio_id, code, kind, issuer, indexer, rate, issued_on, maturity_date, liquidity)
    select p_portfolio_id, n.code, n.kind, n.issuer, n.indexer, n.rate, n.issued_on,
           n.maturity_date, n.liquidity
    from jsonb_to_record(p_paper) as n (
        code text, kind text, issuer text, indexer text, rate numeric, issued_on date,
        maturity_date date, liquidity text
    )
    on conflict (portfolio_id, code) do nothing
    returning id into paper;
    if paper is null then
        raise sqlstate 'PT409' using message = 'fixed_income_exists';
    end if;

    insert into public.fixed_income_movements
        (portfolio_id, paper_id, kind, movement_date, quantity, unit_price, amount,
         idempotency_key)
    select p_portfolio_id, paper, 'application', m.movement_date, m.quantity, m.unit_price,
           m.amount, m.idempotency_key
    from jsonb_to_record(p_movement) as m (
        movement_date date, quantity numeric, unit_price numeric, amount numeric,
        idempotency_key uuid
    );
    return paper;
end $$;

revoke all on function public.drop_empty_fixed_income(),
    public.import_b3_reports(uuid, jsonb, jsonb, jsonb, jsonb, jsonb),
    public.add_fixed_income(uuid, jsonb, jsonb)
    from public, anon, authenticated, service_role;
grant execute on function public.import_b3_reports(uuid, jsonb, jsonb, jsonb, jsonb, jsonb),
    public.add_fixed_income(uuid, jsonb, jsonb) to authenticated;
