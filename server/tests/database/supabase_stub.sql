-- O mínimo do Supabase que as migrations da carteira usam: papéis, auth.users e auth.uid().
create role anon nologin noinherit;
create role authenticated nologin noinherit;
create role service_role nologin noinherit bypassrls;
create role authenticator login noinherit password 'local';
grant anon, authenticated, service_role to authenticator;

create schema auth;
create table auth.users (id uuid primary key, email text);
create function auth.uid() returns uuid language sql stable as $$
    select nullif(current_setting('request.jwt.claims', true)::jsonb ->> 'sub', '')::uuid
$$;
grant usage on schema auth to anon, authenticated, service_role;
grant usage on schema public to anon, authenticated, service_role;

-- O padrão do Supabase dá tudo a todos os papéis: as migrations precisam tirar.
alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
alter default privileges in schema public grant all on functions to anon, authenticated, service_role;
alter default privileges in schema public grant all on sequences to anon, authenticated, service_role;

-- Velas diárias de cripto: a tabela é anterior às migrations.
create table klines_1d (
    symbol text not null, open_time timestamptz not null, open double precision,
    high double precision, low double precision, close double precision,
    close_time timestamptz, primary key (symbol, open_time)
);
alter table klines_1d enable row level security;
create policy "authenticated_select" on klines_1d for select to authenticated using (true);
