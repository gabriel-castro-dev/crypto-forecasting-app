"""Which assets a headline is about, with the real list of names."""

from datetime import datetime, timezone

import pytest

from app.market_data.models import Market
from app.news.matching import AssetMatcher
from app.news.models import AssetKey, FilingType, NewsItem, NewsKind
from app.news.sources import company_names, topic_rules

_B3 = """ABEV3 AMER3 AZUL4 B3SA3 BBAS3 BBDC4 BBSE3 BPAC11 CMIN3 CSNA3 EMBJ3 EQTL3 HGBS11 ITUB3
ITUB4 KNCR11 LIGT3 LREN3 MGLU3 MOTV3 OIBR3 PETR3 PETR4 RAIL3 SANB11 SUZB3 TEND3 TIMS3 VALE3 VAMO3
VBBR3 VIVT3 WEGE3""".split()
_CNPJ = {"PETR3": "33000167000101", "PETR4": "33000167000101"}


@pytest.fixture(scope="module")
def matcher():
    followed = [(AssetKey(Market.B3, symbol), _CNPJ.get(symbol)) for symbol in _B3]
    followed += [(AssetKey(Market.CRYPTO, symbol), None) for symbol in ("BTCUSDT", "ETHUSDT")]
    return AssetMatcher(followed, company_names(), topic_rules())


def _item(title, **changes):
    now = datetime(2026, 12, 29, tzinfo=timezone.utc)
    values = {"kind": NewsKind.NEWS} | changes
    return NewsItem(source="x", title=title, url="https://x.test/a", published_at=now, **values)


def _symbols(matcher, title):
    linked = matcher.link(_item(title))
    return {key.symbol for key in linked.assets} if linked else set()


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Magalu (MGLU3) cai mais de 19%", {"MGLU3"}),
        ("KNCR11 e HGBS11 pagam nesta semana", {"KNCR11", "HGBS11"}),
        ("PETR4 fecha em alta", {"PETR4"}),
        ("Petrobras corta preço do diesel", {"PETR3", "PETR4"}),
        ("Banco do Brasil confirma novo presidente", {"BBAS3"}),
        ("Ações do BB disparam com mudança no comando", {"BBAS3"}),
        ("BB Seguridade distribui lucro", {"BBSE3"}),
        ("CSN Mineração paga dividendos", {"CMIN3"}),
        ("Ações da Vale sobem com minério", {"VALE3"}),
        ("Vale anuncia recompra", {"VALE3"}),
        ("Oi pede recuperação judicial de novo", {"OIBR3"}),
        ("Lucro do Itaú cresce 10%", {"ITUB3", "ITUB4"}),
        ("Bitcoin opera estável à espera da ata", {"BTCUSDT"}),
        ("BTC e ETH recuam", {"BTCUSDT", "ETHUSDT"}),
    ],
)
def test_headline_about_a_followed_asset(matcher, title, expected):
    assert _symbols(matcher, title) == expected


@pytest.mark.parametrize(
    "title",
    [
        "Vale a pena investir em ETFs?",
        "Vale-alimentação: trabalhador gasta mais no mercado",
        "Vale do Silício demite mais uma vez",
        "Presidente da Vale do Ribeira Alimentos renuncia",
        "Quanto vale o dólar hoje",
        "Oi, tudo bem? Golpe pelo telefone cresce",
        "Outubro Azul e a saúde do homem",
        "Rumo a 2027: o que esperar da bolsa brasileira",
        "Vamos falar de juros",
        "Tenda de circo pega fogo",
        "Light, diet ou zero: o que muda",
        "Motiva investidores a queda dos juros",
        "Suzano (SP) tem falta de água",
        "Ao vivo: Copom decide a Selic",
        "Itaú BBA vê Ibovespa em alta",
        "Presidente do Itaú BBA fala sobre juros",
        "Itaú prevê dólar mais fraco",
        "Santander sugere diversificar",
        "S&P eleva rating do Brasil para BB",
        "Negociação de derivativos dispara na B3",
        "XPTO3 não existe",
        "Reajuste PETR4F fracionário",
    ],
)
def test_common_word_or_analyst_is_not_linked(matcher, title):
    assert _symbols(matcher, title) == set()


@pytest.mark.parametrize(
    ("title", "market"),
    [
        ("Ibovespa fecha em alta", Market.B3),
        ("Petrobras corta preço", Market.B3),
        ("Roubo de criptomoedas bate recorde", Market.CRYPTO),
        ("Bitcoin cai com juros nos EUA", Market.CRYPTO),
        ("Petrobras estuda usar Bitcoin", Market.B3),
        ("Ibovespa sobe e Bitcoin cai", Market.B3),
    ],
)
def test_market_of_the_headline(matcher, title, market):
    assert matcher.link(_item(title)).market is market


def test_topic_and_label_only_in_the_exchange_market(matcher):
    def subject(title):
        linked = matcher.link(_item(title))
        return linked.topic, linked.label

    assert subject("Copom mantém a Selic") == ("economy", "rates")
    assert subject("Petrobras corta preço do diesel") == ("companies", None)
    assert subject("Bitcoin cai com guerra na Ucrânia") == (None, None)


def test_headline_outside_the_subject_is_dropped(matcher):
    assert matcher.link(_item("Goleiro desaparece após acidente em Búzios")) is None


def test_filing_is_linked_by_issuer_and_never_by_its_text(matcher):
    filing = {"kind": NewsKind.FILING, "filing_type": FilingType.MATERIAL_FACT}
    by_root = matcher.link(_item("Contrato com a Petrobras", issuer_root="TEND", **filing))
    assert by_root.assets == {AssetKey(Market.B3, "TEND3"): "root"}
    by_cnpj = matcher.link(_item("Fato relevante", issuer_cnpj="33000167000101", **filing))
    assert {key.symbol for key in by_cnpj.assets} == {"PETR3", "PETR4"}
    assert set(by_cnpj.assets.values()) == {"cnpj"}
    assert matcher.link(_item("Petrobras", issuer_root="ZZZZ", **filing)) is None
