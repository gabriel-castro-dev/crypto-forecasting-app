-- Avisos do sino: só o que a pessoa já leu. Os avisos são calculados na hora, a partir dos
-- dados que existem, e nunca gravados.
-- key: identifica o aviso sem dizer qual é o ativo ou o valor (tipo e resumo do assunto).
-- Em mudança de regra, é o id público do aviso.
create table public.notification_reads (
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    key     text not null check (key ~ '^[a-z_]{1,40}:[a-z0-9@-]{1,120}$'),
    read_at timestamptz not null default now(),
    primary key (user_id, key)
);
create index notification_reads_recent_idx on public.notification_reads (user_id, read_at desc);

alter table public.notification_reads enable row level security;
create policy "owner_all" on public.notification_reads for all to authenticated
    using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

revoke all on public.notification_reads from anon, authenticated, service_role;
-- Sem UPDATE: a data da primeira leitura não muda.
grant select, delete, insert (key) on public.notification_reads to authenticated;

-- Guarda as 500 leituras mais recentes de cada pessoa. O PostgREST é público: sem isto, uma
-- conta sozinha poderia encher o banco. Aviso com leitura tão antiga já saiu da lista.
create function public.trim_notification_reads() returns trigger
language plpgsql security invoker set search_path = '' as $$
begin
    delete from public.notification_reads
    where user_id = (select auth.uid())
      and key in (
          select key from public.notification_reads
          where user_id = (select auth.uid())
          order by read_at desc, key
          offset 500
      );
    return null;
end $$;

create trigger trim_reads after insert on public.notification_reads
    for each statement execute function public.trim_notification_reads();

revoke all on function public.trim_notification_reads()
    from public, anon, authenticated, service_role;
