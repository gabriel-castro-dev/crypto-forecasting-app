"""Teste das fontes gratuitas da B3 (Fase 1A). Descartável: não grava dado nenhum.

Mede se cada fonte responde a partir de onde o script roda e se o conteúdo serve.
Imprime só contagens: o log do Actions é público e não deve redistribuir cotações.

Uso: uv run --no-project --with httpx --with pypdf --with exchange_calendars \
       python scripts/probe_b3_sources.py {yahoo,documentos,apoio}
"""

import base64
import collections
import csv
import io
import os
import re
import statistics
import sys
import time
import zipfile
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

import httpx

_UNIVERSE = 150
_HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
_ISIN = re.compile(r"BR[A-Z0-9]{9}\d")
_DATE = re.compile(r"\d{2}/\d{2}/\d{4}")


def report(line: str = "") -> None:
    print(line, flush=True)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as summary:
            summary.write(line + "\n")


def ranking(client: httpx.Client) -> list[tuple[str, str]]:
    """(símbolo, tipo) dos mais negociados do dia por volume financeiro."""
    rows = []
    for kind in ("stock", "fund", "bdr"):
        response = client.get(
            "https://brapi.dev/api/quote/list",
            params={"type": kind, "sortBy": "volume", "sortOrder": "desc", "limit": 300},
        )
        response.raise_for_status()
        rows += response.json()["stocks"]
    wanted = {"stock", "unit", "etf", "fii", "bdr"}
    rows = [
        r
        for r in rows
        if r.get("subType") in wanted and re.fullmatch(r"[A-Z0-9]{4}\d{1,2}", r["stock"])
    ]
    rows.sort(key=lambda r: (r["close"] or 0) * (r["volume"] or 0), reverse=True)
    return [(r["stock"], r["subType"]) for r in rows[:_UNIVERSE]]


def yahoo(client: httpx.Client) -> None:
    import exchange_calendars

    universe = ranking(client)
    kinds = collections.Counter(kind for _, kind in universe)
    report(f"### Yahoo\n\nUniverso: {len(universe)} ativos, {dict(kinds)}")
    sessions = exchange_calendars.get_calendar("BVMF")
    today = datetime.now(timezone.utc).date()
    for label, params, pause in (
        ("carga de 10 anos", {"range": "10y", "interval": "1d", "events": "div,split"}, 0.5),
        ("atualização diária", {"range": "5d", "interval": "1d"}, 0.2),
    ):
        codes, seconds, bars, missing, recent, off_calendar = (
            collections.Counter(),
            [],
            [],
            [],
            0,
            0,
        )
        gaps_by_day, failed = collections.Counter(), []
        started = time.monotonic()
        for symbol, kind in universe:
            t0 = time.monotonic()
            try:
                response = client.get(
                    f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}.SA",
                    params=params,
                )
                codes[response.status_code] += 1
                seconds.append(time.monotonic() - t0)
                result = (
                    (response.json()["chart"]["result"] or [None])[0]
                    if response.is_success
                    else None
                )
            except (httpx.HTTPError, ValueError) as error:
                codes[type(error).__name__] += 1
                result = None
            if not result or not result.get("timestamp"):
                failed.append(f"{symbol} ({kind})")
                time.sleep(pause)
                continue
            closes = result["indicators"]["quote"][0]["close"]
            days = {
                datetime.fromtimestamp(ts, timezone(timedelta(hours=-3))).date()
                for ts, close in zip(result["timestamp"], closes, strict=True)
                if close is not None
            }
            if not days:
                failed.append(f"{symbol} ({kind}) sem preço")
                continue
            bars.append(len(days))
            recent += max(days) >= today - timedelta(days=5)
            if params["range"] == "10y":
                expected = {
                    d.date()
                    for d in sessions.sessions_in_range(
                        str(min(days)), str(today - timedelta(days=1))
                    )
                }
                absent = expected - days
                missing.append(len(absent) / max(len(expected), 1))
                gaps_by_day.update(absent)
                off_calendar += len({d for d in days if d < today} - expected)
            time.sleep(pause)
        report(
            f"\n**{label}**: {len(bars)}/{len(universe)} ativos com dados em {time.monotonic() - started:.0f} s"
        )
        report(f"- Respostas: {dict(codes)}; mediana {statistics.median(seconds or [0]):.2f} s")
        report(f"- Com preço nos últimos 5 dias: {recent}")
        report(f"- Sem dados: {', '.join(failed) or 'nenhum'}")
        if missing:
            report(
                f"- Pregões por ativo: mediana {statistics.median(bars):.0f}, mínimo {min(bars)}"
            )
            report(
                f"- Pregões faltando: mediana {statistics.median(missing):.2%}; acima de 2% em {sum(m > 0.02 for m in missing)} ativos"
            )
            common = [str(d) for d, n in gaps_by_day.most_common(8) if n > len(bars) * 0.5]
            report(
                f"- Dias que faltam em mais da metade dos ativos: {', '.join(common) or 'nenhum'}"
            )
            report(f"- Barras em dia sem pregão segundo o calendário: {off_calendar}")


def documentos(client: httpx.Client) -> None:
    from pypdf import PdfReader

    year = date.today().year
    archive = client.get(
        f"https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_{year}.zip"
    )
    report(f"### CVM (proventos de ações)\n\nÍndice de {year}: HTTP {archive.status_code}")
    if archive.is_success:
        bundle = zipfile.ZipFile(io.BytesIO(archive.content))
        table = io.TextIOWrapper(bundle.open(bundle.namelist()[0]), "latin-1")
        rows = [r for r in csv.DictReader(table, delimiter=";") if "Proventos" in r["Categoria"]]
        rows.sort(key=lambda r: r["Data_Entrega"], reverse=True)
        report(
            f"- Avisos no ano: {len(rows)}, de {len({r['CNPJ_Companhia'] for r in rows})} empresas; mais novo entregue em {rows[0]['Data_Entrega']}"
        )
        outcome = collections.Counter()
        for row in rows[:15]:
            try:
                document = client.get(row["Link_Download"])
                outcome[f"HTTP {document.status_code}"] += 1
                text = " ".join(
                    page.extract_text() or ""
                    for page in PdfReader(io.BytesIO(document.content)).pages
                )
                outcome["texto extraído"] += len(text) > 200
                # A célula da tabela quebra o ISIN em duas linhas: procurar sem espaços.
                outcome["tem ISIN"] += bool(_ISIN.search(re.sub(r"\s+", "", text)))
                outcome["tem 2 datas ou mais"] += len(set(_DATE.findall(text))) >= 2
                outcome["fala em pagamento"] += "pagamento" in text.lower()
            except Exception as error:  # noqa: BLE001 — o teste mede qualquer falha
                outcome[type(error).__name__] += 1
            time.sleep(1)
        report(f"- 15 documentos: {dict(outcome)}")

    report("\n### FNET (rendimentos de FII)\n")
    base = "https://fnet.bmfbovespa.com.br/fnet/publico"
    listing = client.get(
        f"{base}/pesquisarGerenciadorDocumentosDados",
        params={
            "d": 1,
            "s": 0,
            "l": 15,
            "o[0][dataEntrega]": "desc",
            "idCategoriaDocumento": 14,
            "idTipoDocumento": 41,
            "situacao": "A",
        },
    )
    report(f"- Lista: HTTP {listing.status_code}")
    if listing.is_success:
        documents = listing.json()["data"]
        report(f"- Mais novo entregue em {documents[0]['dataEntrega']}")
        outcome, tags = collections.Counter(), collections.Counter()
        for item in documents:
            try:
                raw = client.get(f"{base}/downloadDocumento", params={"id": item["id"]})
                outcome[f"HTTP {raw.status_code}"] += 1
                body = raw.content.strip().strip(b'"')
                xml = (body if body.startswith(b"<") else base64.b64decode(body)).decode(
                    "utf-8", "ignore"
                )
                found = set(re.findall(r"<([A-Za-z]\w+)[\s>]", xml))
                tags.update(found)
                outcome["XML lido"] += bool(found)
                outcome["tem ISIN"] += bool(_ISIN.search(xml))
            except Exception as error:  # noqa: BLE001
                outcome[type(error).__name__] += 1
            time.sleep(1)
        report(f"- 15 documentos: {dict(outcome)}")
        report(
            f"- Campos presentes em quase todos: {', '.join(sorted(t for t, n in tags.items() if n >= 12))}"
        )


def apoio(client: httpx.Client) -> None:
    import exchange_calendars

    report("### Fontes de apoio\n")
    portfolio = base64.b64encode(
        b'{"language":"pt-br","pageNumber":1,"pageSize":120,"index":"IBOV","segment":"1"}'
    ).decode()
    checks = {
        "brapi, lista sem chave": "https://brapi.dev/api/quote/list?limit=5",
        "B3, composição do Ibovespa": f"https://sistemaswebb3-listados.b3.com.br/indexProxy/indexCall/GetPortfolioDay/{portfolio}",
        "Banco Central, série 12": "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados/ultimos/5?formato=json",
        "bolsai, API no ar (consultas pedem chave)": "https://api.usebolsai.com/health",
        "Tesouro Direto": "https://www.tesourotransparente.gov.br/ckan/dataset/taxas-dos-titulos-ofertados-pelo-tesouro-direto",
        "Yahoo, Ibovespa": "https://query1.finance.yahoo.com/v8/finance/chart/%5EBVSP?range=10y&interval=1d",
    }
    for name, url in checks.items():
        try:
            response = client.get(url)
            report(f"- {name}: HTTP {response.status_code}, {len(response.content) / 1024:.0f} KB")
        except httpx.HTTPError as error:
            report(f"- {name}: {type(error).__name__}")
    calendar = exchange_calendars.get_calendar("BVMF")
    report(
        f"- Calendário BVMF: de {calendar.first_session.date()} a {calendar.last_session.date()}"
    )


def main() -> int:
    probe = {"yahoo": yahoo, "documentos": documentos, "apoio": apoio}[sys.argv[1]]
    with httpx.Client(headers=_HEADERS, timeout=40, follow_redirects=True) as client:
        probe(client)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
