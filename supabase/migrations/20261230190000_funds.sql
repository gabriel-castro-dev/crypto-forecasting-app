-- Fundos de investimento na carteira. A B3 não os mostra: vêm do extrato do banco ou da pessoa.
-- Só acrescenta: nenhuma linha existente muda.
-- Dados da pessoa: RLS por auth.uid(), no padrão de 20261230130000_portfolios.sql.
-- Cadastro e cotas são públicos (CVM): RLS + authenticated_select; escrita só service_role.

-- 1. investment_funds: fundos abertos do cadastro da CVM, para achar o CNPJ pelo nome.
--    search_key: as palavras do nome que distinguem um fundo do outro.
--    quotes_since: primeiro mês de cotas já buscado; nulo enquanto ninguém tem o fundo.
create table public.investment_funds (
    cnpj         text primary key check (cnpj ~ '^[0-9A-Z]{12}[0-9]{2}$'),
    name         text not null,
    search_key   text not null,
    fund_class   text,
    tax_rule     text not null
        check (tax_rule in ('stocks', 'long_term', 'short_term', 'exempt', 'unknown')),
    quotes_since date,
    updated_at   timestamptz not null default now()
);
create index investment_funds_search_idx on public.investment_funds (search_key);

-- 2. fund_quotes: cota diária, só dos fundos que alguém tem. subclass vazia: fundo sem
--    subclasses. Cada subclasse tem a própria cota.
create table public.fund_quotes (
    cnpj       text not null references public.investment_funds (cnpj),
    subclass   text not null default '',
    quote_date date not null,
    quota      numeric(27, 12) not null check (quota > 0),
    primary key (cnpj, subclass, quote_date)
);

-- 3. fund_movements: aplicações, resgates e come-cotas.
--    fund_name: como veio no extrato; identifica o fundo enquanto cnpj é nulo.
--    units e quota nulos: lançamento à mão, calculado pela cota da CVM.
--    superseded_by: importação cujo extrato já traz este lançamento feito à mão. Desfazer a
--    importação o traz de volta.
create table public.fund_movements (
    id              uuid primary key default gen_random_uuid(),
    user_id         uuid not null default auth.uid(),
    portfolio_id    uuid not null,
    fund_name       text not null check (char_length(fund_name) between 1 and 160),
    cnpj            text references public.investment_funds (cnpj),
    kind            text not null check (kind in ('application', 'redemption', 'come_cotas')),
    trade_date      date not null check (trade_date >= '1990-01-01'),
    units           numeric(24, 8) check (units > 0),
    quota           numeric(24, 8) check (quota > 0),
    gross           numeric(16, 2) not null check (gross >= 0),
    iof             numeric(16, 2) not null default 0 check (iof >= 0),
    income_tax      numeric(16, 2) not null default 0 check (income_tax >= 0),
    -- Linha do extrato que criou o lançamento; nula no que foi feito à mão.
    fingerprint     text check (fingerprint ~ '^[0-9a-f]{64}$'),
    import_batch_id uuid,
    superseded_by   uuid,
    idempotency_key uuid,
    created_at      timestamptz not null default now(),
    unique (portfolio_id, fingerprint),
    unique (portfolio_id, idempotency_key),
    foreign key (portfolio_id, user_id)
        references public.portfolios (id, user_id) on delete cascade,
    foreign key (import_batch_id, portfolio_id, user_id)
        references public.import_batches (id, portfolio_id, user_id) on delete cascade,
    foreign key (superseded_by, portfolio_id, user_id)
        references public.import_batches (id, portfolio_id, user_id)
        on delete set null (superseded_by),
    check ((units is null) = (quota is null)),
    check ((fingerprint is null) = (import_batch_id is null)),
    check (fingerprint is null or units is not null)
);
create index fund_movements_portfolio_idx on public.fund_movements (portfolio_id, trade_date);
create index fund_movements_user_idx on public.fund_movements (user_id);
create index fund_movements_batch_idx on public.fund_movements (import_batch_id);
create index fund_movements_superseded_idx on public.fund_movements (superseded_by);
create index fund_movements_cnpj_idx on public.fund_movements (cnpj);

-- 4. fund_balances: saldo informado pelo banco, um por fundo e importação.
create table public.fund_balances (
    import_batch_id uuid not null,
    user_id         uuid not null default auth.uid(),
    portfolio_id    uuid not null,
    fund_name       text not null check (char_length(fund_name) between 1 and 160),
    cnpj            text references public.investment_funds (cnpj),
    balance_date    date not null check (balance_date >= '1990-01-01'),
    period_start    date check (period_start >= '1990-01-01'),
    units           numeric(24, 8) not null check (units >= 0),
    quota           numeric(24, 8) not null check (quota >= 0),
    gross           numeric(16, 2) not null check (gross >= 0),
    iof             numeric(16, 2) not null check (iof >= 0),
    income_tax      numeric(16, 2) not null check (income_tax >= 0),
    net             numeric(16, 2) not null check (net >= 0),
    primary key (import_batch_id, fund_name, balance_date),
    foreign key (import_batch_id, portfolio_id, user_id)
        references public.import_batches (id, portfolio_id, user_id) on delete cascade
);
create index fund_balances_portfolio_idx on public.fund_balances (portfolio_id);
create index fund_balances_user_idx on public.fund_balances (user_id);
create index fund_balances_cnpj_idx on public.fund_balances (cnpj);

-- 5. A importação passa a ter um terceiro relatório.
alter table public.import_batches
    drop constraint import_batches_reports_check,
    add constraint import_batches_reports_check
        check (reports <@ array['movements', 'position', 'funds']);

-- 6. RLS e grants.
alter table public.investment_funds enable row level security;
alter table public.fund_quotes      enable row level security;
alter table public.fund_movements   enable row level security;
alter table public.fund_balances    enable row level security;

create policy "authenticated_select" on public.investment_funds
    for select to authenticated using (true);
create policy "authenticated_select" on public.fund_quotes
    for select to authenticated using (true);
create policy "owner_all" on public.fund_movements for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy "owner_all" on public.fund_balances for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

revoke all on public.investment_funds, public.fund_quotes, public.fund_movements,
    public.fund_balances from anon, authenticated, service_role;

grant select on public.investment_funds, public.fund_quotes to authenticated;
grant select, insert, update on public.investment_funds, public.fund_quotes to service_role;
grant select, delete,
    insert (portfolio_id, fund_name, cnpj, kind, trade_date, units, quota, gross, iof,
            income_tax, fingerprint, import_batch_id, idempotency_key),
    update (cnpj, superseded_by)
    on public.fund_movements to authenticated;
grant select,
    insert (import_batch_id, portfolio_id, fund_name, cnpj, balance_date, period_start, units,
            quota, gross, iof, income_tax, net),
    update (cnpj)
    on public.fund_balances to authenticated;
-- Só para somar os fundos à importação que já trouxe uma planilha, na função abaixo.
grant update (reports, accepted) on public.import_batches to authenticated;

-- 7. Limites por pessoa, com a função da migration das carteiras.
create trigger limit_rows after insert on public.fund_movements
    for each statement execute function public.enforce_portfolio_limits(10000);
create trigger limit_rows after insert on public.fund_balances
    for each statement execute function public.enforce_portfolio_limits(5000);

-- 8. Importação dos fundos em uma transação, com o RLS e os grants de quem chama.
--    p_batch_id: importação da planilha enviada junto, para "desfazer" tirar tudo de uma vez.
create function public.import_funds(
    p_portfolio_id uuid, p_batch_id uuid, p_rejected integer, p_movements jsonb,
    p_balances jsonb, p_superseded uuid[]
) returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
    batch    uuid := p_batch_id;
    imported integer;
begin
    perform 1 from public.portfolios where id = p_portfolio_id;
    if not found then
        raise sqlstate 'PT404' using message = 'portfolio_not_found';
    end if;
    -- Duas importações ao mesmo tempo na mesma carteira entram em fila.
    perform pg_advisory_xact_lock(hashtextextended(p_portfolio_id::text, 0));

    if batch is null then
        insert into public.import_batches (portfolio_id, reports, accepted, rejected)
        values (p_portfolio_id, array['funds'], 0, p_rejected)
        returning id into batch;
    end if;

    insert into public.fund_movements
        (portfolio_id, import_batch_id, fund_name, cnpj, kind, trade_date, units, quota, gross,
         iof, income_tax, fingerprint)
    select p_portfolio_id, batch, m.fund_name, m.cnpj, m.kind, m.trade_date, m.units, m.quota,
           m.gross, m.iof, m.income_tax, m.fingerprint
    from jsonb_to_recordset(p_movements) as m (
        fund_name text, cnpj text, kind text, trade_date date, units numeric, quota numeric,
        gross numeric, iof numeric, income_tax numeric, fingerprint text
    )
    on conflict (portfolio_id, fingerprint) do nothing;
    get diagnostics imported = row_count;

    insert into public.fund_balances
        (import_batch_id, portfolio_id, fund_name, cnpj, balance_date, period_start, units,
         quota, gross, iof, income_tax, net)
    select batch, p_portfolio_id, b.fund_name, b.cnpj, b.balance_date, b.period_start, b.units,
           b.quota, b.gross, b.iof, b.income_tax, b.net
    from jsonb_to_recordset(p_balances) as b (
        fund_name text, cnpj text, balance_date date, period_start date, units numeric,
        quota numeric, gross numeric, iof numeric, income_tax numeric, net numeric
    );

    update public.fund_movements set superseded_by = batch
    where portfolio_id = p_portfolio_id and id = any (p_superseded)
      and fingerprint is null and superseded_by is null;

    update public.import_batches
    set accepted = accepted + imported,
        reports = case when 'funds' = any (reports) then reports else reports || 'funds'::text end
    where id = batch and portfolio_id = p_portfolio_id;

    return jsonb_build_object('batch_id', batch, 'imported', imported);
end $$;

-- 9. Planilha da B3 e extrato de fundos enviados juntos: uma transação para os três livros
--    (bolsa, renda fixa e fundos), para nada ficar pela metade.
create function public.import_statements(
    p_portfolio_id uuid, p_batch jsonb, p_transactions jsonb, p_matches jsonb, p_snapshot jsonb,
    p_fixed_income jsonb, p_movements jsonb, p_balances jsonb, p_superseded uuid[]
) returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
    result jsonb;
    funds  jsonb;
begin
    result := public.import_b3_reports(
        p_portfolio_id, p_batch, p_transactions, p_matches, p_snapshot, p_fixed_income
    );
    funds := public.import_funds(
        p_portfolio_id, (result ->> 'batch_id')::uuid, 0, p_movements, p_balances, p_superseded
    );
    return result || jsonb_build_object('funds', funds -> 'imported');
end $$;

-- 10. Fundos que alguém tem, para o job saber que cotas buscar. Não diz quem nem quanto.
--    O teto impede que uma conta sozinha encha o banco de cotas; os mais comuns vêm primeiro.
create function public.held_funds() returns table (cnpj text, first_day date)
language sql stable security definer set search_path = '' as $$
    select held.cnpj, min(held.day)
    from (
        select m.user_id, m.cnpj, m.trade_date as day from public.fund_movements m
        union all
        select b.user_id, b.cnpj, coalesce(b.period_start, b.balance_date)
        from public.fund_balances b
    ) as held
    where held.cnpj is not null
    group by held.cnpj
    order by count(distinct held.user_id) desc, held.cnpj
    limit 300
$$;

revoke all on function public.held_funds(),
    public.import_funds(uuid, uuid, integer, jsonb, jsonb, uuid[]),
    public.import_statements(uuid, jsonb, jsonb, jsonb, jsonb, jsonb, jsonb, jsonb, uuid[])
    from public, anon, authenticated, service_role;
grant execute on function public.import_funds(uuid, uuid, integer, jsonb, jsonb, uuid[]),
    public.import_statements(uuid, jsonb, jsonb, jsonb, jsonb, jsonb, jsonb, jsonb, uuid[])
    to authenticated;
grant execute on function public.held_funds() to service_role;
