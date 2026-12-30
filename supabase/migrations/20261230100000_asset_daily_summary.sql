-- Fase 2: resumo do último dia fechado de cada ativo, para as listas do Descobrir e
-- para a leitura do dia da B3. Só uma view: nenhuma tabela, nenhuma escrita.
--
-- A conta fica no banco porque a volatilidade pede 12 meses de barras por ativo
-- (cerca de 40 mil linhas), e o PostgREST devolve no máximo 1.000 por resposta.
-- O LATERAL lê só as últimas barras de cada ativo pela chave primária.
--
-- Sem esta view, só GET /assets/lists e a leitura do dia da B3 respondem 503.
--
-- change_pct usa close; a volatilidade usa adj_close, para provento não virar oscilação.
-- Cripto tem a vela do dia corrente ainda aberta (ADR-0004): ela fica de fora.
-- volatility_pct é nula com menos de 60 retornos.

create or replace view public.asset_daily_summary
with (security_invoker = true) as
select
    a.market,
    a.symbol,
    a.name,
    a.asset_class,
    s.*
from public.assets a
cross join lateral (
    select
        max(r.trade_date) as trade_date,
        max(r.close) filter (where r.position = 1) as close,
        (max(r.close) filter (where r.position = 1)
            / max(r.close) filter (where r.position = 2) - 1) * 100 as change_pct,
        max(r.close * r.volume) filter (where r.position = 1) as financial_volume,
        case when count(r.log_return) >= 60
            then stddev_samp(r.log_return) * sqrt(252) * 100
        end as volatility_pct
    from (
        select
            b.trade_date,
            b.close,
            b.volume,
            row_number() over (order by b.trade_date desc) as position,
            ln(b.adj_close / lag(b.adj_close) over (order by b.trade_date)) as log_return
        from (
            select d.trade_date, d.close, d.adj_close, d.volume
            from public.daily_bars d
            where d.asset_id = a.id
            order by d.trade_date desc
            limit 253
        ) b
    ) r
    having count(*) > 0
) s
where a.market = 'b3' and a.is_active
union all
select
    'crypto' as market,
    y.symbol,
    y.symbol as name,
    'crypto' as asset_class,
    s.*
from public.symbols y
cross join lateral (
    select
        max(r.trade_date) as trade_date,
        max(r.close) filter (where r.position = 1) as close,
        (max(r.close) filter (where r.position = 1)
            / max(r.close) filter (where r.position = 2) - 1) * 100 as change_pct,
        max(r.quote_asset_volume) filter (where r.position = 1) as financial_volume,
        case when count(r.log_return) >= 60
            then stddev_samp(r.log_return) * sqrt(365) * 100
        end as volatility_pct
    from (
        select
            b.trade_date,
            b.close,
            b.quote_asset_volume,
            row_number() over (order by b.trade_date desc) as position,
            ln(b.close / lag(b.close) over (order by b.trade_date)) as log_return
        from (
            select
                (k.open_time at time zone 'utc')::date as trade_date,
                k.close::double precision as close,
                k.quote_asset_volume::double precision as quote_asset_volume
            from public.klines_1d k
            where k.symbol = y.symbol
              and k.open_time <= now() - interval '1 day'
              and k.close > 0
            order by k.open_time desc
            limit 366
        ) b
    ) r
    having count(*) > 0
) s;

comment on view public.asset_daily_summary is
    'Último dia fechado de cada ativo, com variação, volume financeiro e volatilidade anual. Fonte de GET /api/v1/assets/lists.';

revoke all on public.asset_daily_summary from public, anon, authenticated;
grant select on public.asset_daily_summary to authenticated, service_role;
