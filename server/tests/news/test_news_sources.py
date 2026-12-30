"""Offline tests of the news sources. Headlines are made up; the formats are the real ones."""

import io
import json
import zipfile
from datetime import date, datetime, timezone
from unittest.mock import patch

import httpx
import pytest

from app.market_data.models import MarketDataError
from app.market_data.providers import cvm
from app.news.models import FilingType, NewsKind
from app.news.providers import b3_plantao
from app.news.providers.b3_plantao import B3Filings
from app.news.providers.cvm_ipe import CvmFilings
from app.news.providers.rss import RssFeed
from app.news.sources import all_sources
from app.news.text import MAX_TITLE, clean_title, safe_url

_HOST = "jornal.test"


def _utc(*parts):
    return datetime(*parts, tzinfo=timezone.utc)


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


# Título e link


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  Empresa \n anuncia  plano ", "Empresa anuncia plano"),
        ("P&amp;G &#8216;sobe&#8217;", "P&G ‘sobe’"),
        ("Empresa <b>sobe</b> 3%", "Empresa sobe 3%"),
        ("&lt;script&gt;alert(1)&lt;/script&gt;Alta", "alert(1) Alta"),
        ("&amp;lt;img src=x onerror=alert(1)&amp;gt;Alta", "Alta"),
        ("PIB cresce < 2% e juro > 10%", "PIB cresce < 2% e juro > 10%"),
        ("desem\u00adpenho \u202etxet", "desempenho txet"),
        (" <br/> ", None),
        (None, None),
    ],
)
def test_title_is_plain_text(raw, expected):
    assert clean_title(raw) == expected


def test_title_has_a_size_limit():
    assert len(clean_title("a" * 5000)) == MAX_TITLE


def test_link_loses_tracking_so_the_same_article_is_one():
    assert safe_url(f"https://{_HOST}/a/b?utm_source=x#c", _HOST) == f"https://{_HOST}/a/b"


@pytest.mark.parametrize(
    "link",
    [
        "javascript:alert(1)",
        "data:text/html,x",
        f"http://{_HOST}/a",
        f"//{_HOST}/a",
        "https://outro.test/a",
        f"https://{_HOST}.outro.test/a",
        f"https://{_HOST}@outro.test/a",
        f"https://outro.test@{_HOST}/a",
        f"https://{_HOST}:8443/a",
        f"https://{_HOST}\\@outro.test/a",
        f'https://{_HOST}/a"onclick="x',
        f"https://{_HOST}/a b",
        f"https://{_HOST}/",
        "https://[/a",
        f"https://{_HOST}/" + "a" * 2000,
        "",
        None,
    ],
)
def test_link_outside_the_site_of_the_source_is_refused(link):
    assert safe_url(link, _HOST) is None


# RSS


def _feed(*entries):
    items = "".join(
        f"<item><title>{title}</title><link>{link}</link><pubDate>{day}</pubDate>"
        "<description>Resumo</description><author>Autora</author></item>"
        for title, link, day in entries
    )
    return f'<?xml version="1.0"?><rss version="2.0"><channel>{items}</channel></rss>'.encode()


def _rss(answers, **options):
    """Feed that answers each page in turn."""

    def handler(request):
        return httpx.Response(200, content=answers[int(request.url.params.get("paged", 1)) - 1])

    return RssFeed("jornal", f"https://{_HOST}/feed", _HOST, _client(handler), pause=0, **options)


def test_feed_keeps_only_title_link_and_date_in_utc():
    feed = _feed(
        ("Um", f"https://{_HOST}/1", "Tue, 29 Dec 2026 19:58:00 -0300"),
        ("Dois", f"https://{_HOST}/2", "Tue, 29 Dec 2026 12:00:00 -0000"),
        ("Velha", f"https://{_HOST}/3", "Mon, 01 Dec 2026 12:00:00 +0000"),
    )
    first, second = _rss([feed]).fetch(_utc(2026, 12, 28))
    assert (first.title, first.url) == ("Um", f"https://{_HOST}/1")
    assert first.published_at == _utc(2026, 12, 29, 22, 58)
    assert second.published_at == _utc(2026, 12, 29, 12)
    assert (first.kind, first.filing_type, first.time_known) == (NewsKind.NEWS, None, True)


def test_unusable_entries_do_not_stop_the_others():
    feed = _feed(
        ("Sem data", f"https://{_HOST}/1", "ontem"),
        ("Link ruim", "javascript:alert(1)", "Tue, 29 Dec 2026 12:00:00 +0000"),
        ("", f"https://{_HOST}/3", "Tue, 29 Dec 2026 12:00:00 +0000"),
        ("Boa", f"https://{_HOST}/4", "Tue, 29 Dec 2026 12:00:00 +0000"),
    )
    assert [item.title for item in _rss([feed]).fetch(_utc(2026, 12, 28))] == ["Boa"]


def test_older_pages_are_read_until_the_wanted_period():
    pages = [
        _feed((f"P{day}", f"https://{_HOST}/{day}", f"{day} Dec 2026 12:00:00 +0000"))
        for day in (29, 28, 27, 26)
    ]
    found = _rss(pages, max_pages=4).fetch(_utc(2026, 12, 28))
    assert [item.title for item in found] == ["P29", "P28"]


@pytest.mark.parametrize(
    "content",
    [
        b"<html><p>Fora do ar",
        b"",
        _feed(),
        b'<!DOCTYPE r [<!ENTITY a SYSTEM "file:///etc/passwd">]><rss>&a;</rss>',
        b'<!DOCTYPE r [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]><rss>&b;</rss>',
        b"<rss>" + b" " * (5 * 1024 * 1024) + b"</rss>",
    ],
    ids=["html", "vazio", "sem notícias", "entidade externa", "entidade que cresce", "gigante"],
)
def test_broken_or_hostile_feed_is_a_source_error(content):
    with pytest.raises(MarketDataError):
        _rss([content]).fetch(_utc(2026, 12, 28))


# B3


def _b3(*headlines, answer=None):
    rows = [
        {
            "NwsMsg": {
                "IdAgencia": 18,
                "content": None,
                "dateTime": "2026-12-29 19:53:42",
                "headline": headline,
                "id": 100 + number,
            }
        }
        for number, headline in enumerate(headlines)
    ]
    asked = []

    def handler(request):
        asked.append(request.url.params)
        return httpx.Response(200, content=json.dumps(rows if answer is None else answer))

    with patch.object(b3_plantao, "datetime", wraps=datetime) as clock:
        clock.now.return_value = _utc(2026, 12, 30, 1)
        return B3Filings(_client(handler)).fetch(_utc(2026, 12, 28)), asked[0]


@pytest.mark.parametrize(
    ("headline", "root", "title", "filing_type"),
    [
        (
            "TENDA (TEND-NM) - Fato Relevante - 28/12/26 (R)(N)",
            "TEND",
            "Fato relevante",
            FilingType.MATERIAL_FACT,
        ),
        (
            "FII HEDGEBS (HGBS) 08.431.747/0001-06 - Fato Relevante - 29/12/2026",
            "HGBS",
            "Fato relevante",
            FilingType.MATERIAL_FACT,
        ),
        (
            "FII AUTONOMY (AIEC) Fato Relevante - 28/12/2026(N)",
            "AIEC",
            "Fato relevante",
            FilingType.MATERIAL_FACT,
        ),
        (
            "B3 (B3SA-NM) - Outros Comunicados ao Mercado - 29/12/26",
            "B3SA",
            "Comunicado ao mercado",
            FilingType.NOTICE,
        ),
        (
            "CASAS BAHIA (BHIA-NM) - Esclarecimentos de questionamentos CVM/B3- 08/12/26",
            "BHIA",
            "Resposta a perguntas da CVM ou da B3",
            FilingType.NOTICE,
        ),
        (
            "PAGUE MENOS (PGMN-NM) - Polit. Divulgacao Ato ou Fato Relevante - 23/12/26",
            "PGMN",
            "Polit. Divulgacao Ato ou Fato Relevante",
            FilingType.OTHER,
        ),
    ],
)
def test_b3_headline_gives_issuer_and_type(headline, root, title, filing_type):
    [item], _ = _b3(headline)
    assert (item.issuer_root, item.title, item.filing_type) == (root, title, filing_type)


def test_b3_time_is_from_brasilia_and_the_link_opens_the_document():
    [item], asked = _b3("TENDA (TEND-NM) - Fato Relevante - 29/12/26")
    assert item.published_at == _utc(2026, 12, 29, 22, 53, 42)
    assert item.url == (
        "https://sistemasweb.b3.com.br/PlantaoNoticias/Noticias/Detail"
        "?idNoticia=100&agencia=18&dataNoticia=2026-12-29+19%3A53%3A42"
    )
    # 28/12 à 0h UTC ainda é dia 27 em Brasília; 30/12 à 1h ainda é dia 29.
    assert (asked["dataInicial"], asked["dataFinal"]) == ("2026-12-27", "2026-12-29")


def test_b3_credit_papers_and_daily_fund_data_are_left_out():
    found, _ = _b3(
        "OPEA (RBRA) CRI E:1 S:316 FATO RELEVANTE - 29/12/2026",
        "TREND SELIC (LFTX) 65.573.794/0001-28 - Dados diarios  - 28/12/2026",
        "EMISSORES EM SITUACAO ESPECIAL",
    )
    assert found == []


@pytest.mark.parametrize("answer", [{"erro": 1}, [{"Outro": {}}], [None], "manutenção"])
def test_b3_new_format_is_a_source_error(answer):
    with pytest.raises(MarketDataError):
        _b3(answer=answer)


# CVM

_CVM_LINK = "https://www.rad.cvm.gov.br/ENET/frmDownloadDocumento.aspx?Tela=ext&numProtocolo=1"


def _cvm(*rows):
    header = "CNPJ_Companhia;Categoria;Assunto;Data_Entrega;Link_Download"
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as bundle:
        table = "\n".join([header, *(";".join(row) for row in rows)])
        bundle.writestr("ipe.csv", table.encode("latin-1"))
    client = _client(lambda request: httpx.Response(200, content=archive.getvalue()))
    with patch.object(cvm, "date", wraps=date) as clock:
        clock.today.return_value = date(2026, 12, 30)
        return CvmFilings(client).fetch(_utc(2026, 12, 28))


def test_cvm_documents_of_the_last_weeks_without_a_time():
    company = "11.222.333/0001-81"
    fact, notice = _cvm(
        (company, "Fato Relevante", "Venda de ativo", "2026-12-22", _CVM_LINK),
        (company, "Comunicado ao Mercado", "", "2026-12-23", _CVM_LINK + "2"),
        (company, "Fato Relevante", "Antigo", "2026-11-01", _CVM_LINK),
        (company, "Assembleia", "Ata", "2026-12-22", _CVM_LINK),
        (company, "Fato Relevante", "Outro site", "2026-12-22", "https://outro.test/?a=1"),
    )
    assert (fact.title, fact.filing_type) == ("Venda de ativo", FilingType.MATERIAL_FACT)
    assert (fact.issuer_cnpj, fact.url) == ("11222333000181", _CVM_LINK)
    assert (fact.published_at, fact.time_known) == (_utc(2026, 12, 22, 3), False)
    assert (notice.title, notice.filing_type) == ("Comunicado ao mercado", FilingType.NOTICE)


# Configuração


def test_configured_sources_are_the_ones_the_plan_allows():
    client = _client(lambda request: httpx.Response(500))
    ids = {source.id for source in all_sources()}
    assert ids == {"b3", "cvm", "infomoney", "valor", "valor-investe", "agencia-brasil"} | {
        "bora-investir",
        "agencia-brasil-mundo",
    }
    for source in all_sources():
        assert source.build(client).source == source.id
        assert source.kind != "rss" or (source.url.startswith("https://") and source.link_host)
