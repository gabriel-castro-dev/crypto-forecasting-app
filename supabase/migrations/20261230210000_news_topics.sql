-- Fase 9, segunda entrega: assunto e rótulo de cada manchete, para a tela Notícias.
-- Só acrescenta duas colunas e um índice: nenhuma linha muda. As manchetes já gravadas ficam sem
-- assunto; as das últimas 48 horas ganham o delas na próxima coleta.
-- Acesso: o da tabela (RLS + authenticated_select; escrita só service_role).
--
-- Antes desta migration, a coleta grava sem eles, e só a busca por assunto responde 503.

alter table public.news_items
    add column topic text check (
        topic in (
            'market_close', 'payouts', 'companies', 'analysts', 'economy', 'world', 'tax'
        )
    ),
    -- A palavra do quadradinho em economia e mundo: 'rates', 'oil'. O banco confere só o
    -- formato, porque a lista vive em server/app/news/config/topics.yml e pode crescer.
    add column label text check (label ~ '^[a-z][a-z_]{1,29}$'),
    -- Documento oficial não tem assunto: o título dele não diz qual é.
    add constraint news_items_topic_only_in_news check (topic is null or kind = 'news'),
    add constraint news_items_label_needs_topic check (label is null or topic is not null);

create index news_items_topic_idx
    on public.news_items (topic, published_at desc, id desc)
    where topic is not null;

comment on column public.news_items.topic is
    'Assunto pelas palavras do título (server/app/news/config/topics.yml). Nulo: cripto, documento oficial ou manchete anterior a esta coluna.';
comment on column public.news_items.label is
    'Rótulo curto de economia, mundo e pregão, da mesma lista. Nulo nos outros assuntos.';
