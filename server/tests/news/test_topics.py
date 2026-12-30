"""The subject of each headline, with the real lists. Every title is invented."""

import re

import pytest

from app.news.sources import topic_rules


@pytest.mark.parametrize(
    ("title", "topic"),
    [
        ("Ibovespa fecha em alta de 0,4% com bancos", "market_close"),
        ("Mercados hoje: ata e emprego no radar", "market_close"),
        ("LCI e LCA passam a pagar IR no ano que vem", "tax"),
        ("Come-cotas chega em maio", "tax"),
        ("Empresa Exemplo aprova JCP de R$ 0,10 por ação", "payouts"),
        ("Exemplo SA pede recuperação judicial", "companies"),
        ("Exemplo tem preço-alvo elevado", "analysts"),
        ("XP vê dividendos maiores neste ano", "analysts"),
        ("Dividendos podem chegar a 12%, prevê Goldman Sachs", "analysts"),
        ("Mercado reduz projeção de inflação no Focus", "analysts"),
        ("Dólar cai com cessar-fogo no Oriente Médio", "economy"),
        ("Desemprego cai no trimestre", "economy"),
        ("Rússia faz novo ataque à Ucrânia", "world"),
        ("Petróleo dispara após reunião da Opep", "world"),
        ("Inflação na Argentina sobe em maio", "world"),
    ],
)
def test_topic(title, topic):
    assert topic_rules().topic_of(title) == topic


@pytest.mark.parametrize(
    "title",
    [
        "Goleiro é campeão da Copa do Mundo",
        "Loteria: ganhador leva prêmio e quer investir em ações",
        "Ator vende mansão por R$ 5 milhões",
        "Mini-índice: ponto de entrada para hoje",
        "Hospital inaugura ala nova",
        "Ataque de abelhas fecha parque",
    ],
)
def test_what_is_not_about_money_invested_is_left_out(title):
    assert topic_rules().topic_of(title) is None


def test_headline_about_a_followed_asset_is_always_kept():
    topic_of = topic_rules().topic_of
    assert topic_of("Exemplo patrocina a Copa do Mundo", about_company=True) == "companies"
    assert topic_of("Exemplo reduz preço da gasolina", about_company=True) == "companies"
    assert topic_of("Exemplo anuncia dividendos", about_company=True) == "payouts"
    assert topic_of("Analistas recomendam Exemplo", about_company=True) == "analysts"


@pytest.mark.parametrize(
    ("title", "topic", "label"),
    [
        ("Copom mantém a Selic", "economy", "rates"),
        ("Taxas dos DIs caem com inflação menor", "economy", "rates"),
        ("Dólar cai com inflação menor", "economy", "dollar"),
        ("Governo central tem déficit em abril", "economy", "public_accounts"),
        ("PIB cresce 0,3%", "economy", "brazil"),
        ("Petróleo sobe com ataque a navio", "world", "oil"),
        ("EUA atacam navio de Cuba", "world", "war"),
        ("Fed mantém juros", "world", "usa"),
        ("PIB do Japão encolhe", "world", "world"),
        ("Ibovespa sobe com juros", "market_close", "exchange"),
        ("Analistas veem juros menores", "analysts", None),
    ],
)
def test_label(title, topic, label):
    found = topic_rules().label_of(title, topic)
    assert (found and found.id) == label


def test_labels_fit_what_the_database_accepts():
    assert all(re.fullmatch(r"[a-z][a-z_]{1,29}", label) for label in topic_rules().labels)
