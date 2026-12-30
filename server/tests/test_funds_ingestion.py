"""Offline tests for the CVM fund files, the name matching and the daily job."""

import io
import sys
import zipfile
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

import httpx
import pytest
from postgrest.exceptions import APIError

from app.ingestion.funds import ingest_funds
from app.market_data.fund_names import match_fund, search_key
from app.market_data.models import FundQuote, ListedFund, MarketDataError
from app.market_data.providers.cvm_funds import CvmFunds

A, B = "11222333000181", "00444555000199"
REGISTRY = """\
CNPJ_Classe;Tipo_Classe;Denominacao_Social;Situacao;Classificacao;Classificacao_Anbima;Tributacao_Longo_Prazo;Exclusivo;Publico_Alvo
11222333000181;Classes de Cotas de Fundos FIF;BANCO "X" FICTICIO FUNDO DE INVESTIMENTO EM AÇÕES;Em Funcionamento Normal;Ações;Ações Livre;N/A;N;Público Geral
444555000199;Classes de Cotas de Fundos FIF;FICTICIO RENDA FIXA LONGO PRAZO;Em Funcionamento Normal;Renda Fixa;;N/A;N;Qualificado
33222333000181;Classes de Cotas de Fundos FIF;FICTICIO FIF INCENTIVADO DE INVESTIMENTO EM INFRAESTRUTURA;Em Funcionamento Normal;Renda Fixa;;S;;
34222333000181;Classes de Cotas de Fundos FIF;FICTICIO MULTIMERCADO;Em Funcionamento Normal;Multimercado;;N/A;N;Público Geral
35222333000181;Classes de Cotas de Fundos FII;FICTICIO FII;Em Funcionamento Normal;;;;N;
36222333000181;Classes de Cotas de Fundos FIF;FICTICIO FECHADO;Em Liquidação;Ações;;;N;
37222333000181;Classes de Cotas de Fundos FIF;FICTICIO EXCLUSIVO;Em Funcionamento Normal;Ações;;;S;
38222333000181;Classes de Cotas de Fundos FIF;FICTICIO PREV;Em Funcionamento Normal;Ações;Previdência Ações Ativo;;N;
"""
QUOTES = """\
TP_FUNDO_CLASSE;CNPJ_FUNDO_CLASSE;ID_SUBCLASSE;DT_COMPTC;VL_TOTAL;VL_QUOTA
CLASSES - FIF;11.222.333/0001-81;;2026-12-01;1.0;2.500000000000
CLASSES - FIF;11.222.333/0001-81;;2026-12-01;1.0;2.500000000000
CLASSES - FIF;11.222.333/0001-81;;2026-12-02;0.0;0.000000000000
CLASSES - FIF;00.444.555/0001-99;ABC123;2026-12-01;1.0;1.100000000000
CLASSES - FIF;99.444.555/0001-99;;2026-12-01;1.0;1.100000000000
"""


def provider(files: dict[str, str]):
    def answer(request):
        name = request.url.path.rpartition("/")[2]
        if name not in files:
            return httpx.Response(404)
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as bundle:
            bundle.writestr(
                name.replace("fundo_classe.zip", "classe.csv").replace(".zip", ".csv"),
                files[name].encode("latin-1"),
            )
        return httpx.Response(200, content=output.getvalue())

    return CvmFunds(httpx.Client(transport=httpx.MockTransport(answer)))


def test_registry_keeps_open_funds_with_the_tax_rule():
    funds = provider({"registro_fundo_classe.zip": REGISTRY}).list_funds()
    assert [(f.cnpj, f.tax_rule) for f in funds] == [
        (A, "stocks"),
        (B, "long_term"),
        ("33222333000181", "exempt"),
        ("34222333000181", "unknown"),
    ]
    assert funds[0].name.startswith('BANCO "X"')


def test_quotes_only_of_the_funds_asked_and_without_repeated_lines():
    source = provider({"inf_diario_fi_202612.zip": QUOTES})
    assert source.fetch_quotes(date(2026, 12, 1), {A, B}) == [
        FundQuote(A, "", date(2026, 12, 1), Decimal("2.5")),
        FundQuote(B, "ABC123", date(2026, 12, 1), Decimal("1.1")),
    ]
    with pytest.raises(MarketDataError, match="404"):
        source.fetch_quotes(date(2026, 11, 1), {A})
    changed = provider({"inf_diario_fi_202612.zip": QUOTES.replace("VL_QUOTA", "COTA")})
    with pytest.raises(MarketDataError, match="Formato"):
        changed.fetch_quotes(date(2026, 12, 1), {A})


def fund(name, fund_class="Multimercado"):
    return {"cnpj": A, "name": name, "fund_class": fund_class, "search_key": search_key(name)}


FUNDS = [
    fund("CASA CARTEIRA CRÉDITO FUNDO DE INVESTIMENTO FINANCEIRO MULTIMERCADO CRÉDITO PRIVADO"),
    fund("CASA CARTEIRA JUROS FUNDO DE INVESTIMENTO FINANCEIRO MULTIMERCADO RESP LIMITADA"),
    fund("CASA DIVIDENDOS FUNDO DE INVESTIMENTO FINANCEIRO EM AÇÕES", "Ações"),
    fund("CASA DIVIDENDOS FUNDO DE INVESTIMENTO FINANCEIRO MULTIMERCADO"),
]


def test_name_of_the_statement_finds_one_fund_only_without_doubt():
    assert match_fund("CASA DIVIDENDOS FIA", FUNDS) == (FUNDS[2], [])
    assert match_fund("CASA CARTEIRA CREDITO FIM CP", FUNDS)[0] == FUNDS[0]
    match, close = match_fund("CASA CARTEIRA FIM", FUNDS)
    assert match is None and close[:2] == FUNDS[:2]
    match, close = match_fund("CASA DIVIDENDOS", FUNDS)
    assert match is None and len(close) >= 2
    match, close = match_fund("CASA DIVID FIA", FUNDS)
    assert match is None and close == [FUNDS[2]]
    assert match_fund("NADA PARECIDO", FUNDS) == (None, [])


def job(held, collected, today, last_success=None, fail=()):
    source, repo = MagicMock(), MagicMock()
    source.list_funds.return_value = [ListedFund(A, "FICTICIO", None, "stocks")]
    repo.sync_registry.return_value = 1
    repo.held.return_value = held
    repo.quotes_since.return_value = collected
    repo.upsert_quotes.side_effect = len

    def quotes(month, cnpjs):
        if month in fail:
            raise MarketDataError("HTTP 404")
        return [FundQuote(cnpj, "", month, Decimal(1)) for cnpj in cnpjs]

    source.fetch_quotes.side_effect = quotes
    report = ingest_funds(source, repo, today, last_success)
    since = {}
    for call in repo.set_quotes_since.call_args_list:
        since |= dict.fromkeys(call.args[0], call.args[1])
    return report, since


def test_first_collection_goes_back_to_the_first_movement():
    report, since = job({A: date(2026, 10, 20)}, {A: None}, date(2026, 12, 30))
    assert report.months == ["2026-12", "2026-11", "2026-10"]
    assert since == {A: date(2026, 10, 1)}


def test_later_collections_read_only_this_month_and_the_previous_one():
    report, since = job(
        {A: date(2024, 1, 5)}, {A: date(2023, 12, 1)}, date(2026, 12, 30), date(2026, 12, 29)
    )
    assert (report.months, since) == (["2026-12", "2026-11"], {})
    report, _ = job(
        {A: date(2024, 1, 5)}, {A: date(2023, 12, 1)}, date(2026, 12, 30), date(2026, 9, 29)
    )
    assert report.months[-1] == "2026-09"


def test_long_history_comes_in_parts_and_a_failed_month_is_tried_again():
    report, since = job({A: date(2020, 1, 5)}, {A: None}, date(2026, 12, 30))
    assert (len(report.months), since) == (14, {A: date(2025, 11, 1)})
    failed = date(2026, 10, 1)
    report, since = job({A: date(2026, 9, 20)}, {A: None}, date(2026, 12, 30), fail=[failed])
    assert since == {A: date(2026, 11, 1)}
    assert report.problems == ["2026-10: HTTP 404"]


def test_file_of_a_new_month_may_not_exist_yet():
    january = date(2027, 1, 1)
    report, _ = job({A: date(2026, 12, 20)}, {A: None}, date(2027, 1, 4), fail=[january])
    assert (report.problems, report.months) == ([], ["2026-12"])
    report, _ = job({A: date(2026, 12, 20)}, {A: None}, date(2027, 1, 20), fail=[january])
    assert report.problems


def test_nobody_has_funds():
    report, _ = job({}, {}, date(2026, 12, 30))
    assert (report.held, report.months) == (0, [])


def test_job_without_the_migration_warns_and_succeeds():
    import jobs

    missing = APIError({"code": "PGRST205", "message": "x"})
    with (
        patch.object(sys, "argv", ["jobs.py", "funds"]),
        patch.object(jobs, "setup_logging"),
        patch.object(jobs, "IngestionRunsRepository") as runs,
        patch.object(jobs, "FundQuotesRepository"),
        patch.object(jobs, "ingest_funds", side_effect=missing),
    ):
        runs.return_value.last_success.return_value = None
        assert jobs.main() == 0
        runs.return_value.record.assert_not_called()
