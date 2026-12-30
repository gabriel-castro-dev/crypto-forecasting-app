"""Offline tests for B3 payouts: sources, rules, ingestion and persistence.

The notices below follow the real forms, with made-up companies and amounts.
"""

import base64
import io
import json
import sys
import unittest
import zipfile
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from postgrest.exceptions import APIError

from app.ingestion.b3_events import ingest_events
from app.market_data.calendar import next_session, session_closes
from app.market_data.http import get_bytes
from app.market_data.models import (
    AnnouncedSplit,
    AssetClass,
    AssetProfile,
    CorporateEvent,
    EventType,
    MarketDataError,
    Notice,
    NoticeBatch,
    SplitKind,
)
from app.market_data.payouts import AssetLinker, merge
from app.market_data.providers import cvm, fnet
from app.market_data.providers.b3 import B3Registry
from app.repositories.corporate_events_repository import CorporateEventsRepository
from app.repositories.market_sessions_repository import MarketSessionsRepository
from app.repositories.splits_repository import SplitsRepository

_TODAY = date(2026, 12, 30)
_ON, _PN, _UNIT = "BRABCDACNOR1", "BRABCDACNPR8", "BRABCDCDAM13"
_FII = "BRFUNDCTF004"


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def _event(amount="0.50", record=date(2026, 12, 21), payment=date(2027, 2, 22), **changes):
    values = {
        "event_type": EventType.JCP,
        "approved_on": date(2026, 12, 2),
        "source": "b3",
        "isin": _ON,
    } | changes
    return CorporateEvent(
        amount=Decimal(amount), record_date=record, payment_date=payment, **values
    )


def _notice_event(*args, **changes):
    values = {"event_type": EventType.UNSPECIFIED, "source": "cvm", "source_ref": "100"}
    return _event(*args, **values | changes)


def _split(ratio=2, ex_date=date(2026, 12, 28), isin=_ON):
    return AnnouncedSplit(SplitKind.SPLIT, ex_date, Decimal(ratio), isin)


_CVM_FORM = """Provento
Denominação Social Protocolo IPE
EMPRESA TESTE S.A. 10/12/2026  000000IPE101220260137610637-31  Reunião da
Administração  Conselho de Administração  Ata
Data Aprovação Ultimo dia de negociação com Direitos
02/12/2026 21/12/2026
Protocolo Provento Versão Data Envio
1599541 {version} 10/12/2026
Código ISIN Valor Bruto
(R$/Unidade)
Período
Base
Data
Pagamento
{rows}
Parcelamento
Dia de Pagamento das Parcelas Valor Bruto (R$/Unidade)
{instalments}"""


class CvmFormTests(unittest.TestCase):
    def _read(self, rows, instalments="", version=1):
        text = _CVM_FORM.format(rows=rows, instalments=instalments, version=version)
        return cvm.parse_notice_text(text)

    def test_isin_and_amount_broken_in_two_lines(self):
        version, notice = self._read(
            "BRABCDACN\nOR1\n0,1198248599\n6\n2º Trimestre 2026 Não A Vista 26/11/2026\n"
            "BRABCDCDA\nM13\n0,3594745798\n8\n2º Trimestre 2026 Não A Vista 26/11/2026",
            version=3,
        )
        self.assertEqual((version, notice.ref), (3, "1599541"))
        self.assertEqual(
            [(e.isin, e.amount) for e in notice.events],
            [(_ON, Decimal("0.11982485996")), (_UNIT, Decimal("0.35947457988"))],
        )
        first = notice.events[0]
        self.assertEqual(first.approved_on, date(2026, 12, 2))
        self.assertEqual(first.record_date, date(2026, 12, 21))
        self.assertEqual(first.payment_date, date(2026, 11, 26))
        self.assertEqual(first.event_type, EventType.UNSPECIFIED)

    def test_payment_without_a_date(self):
        _, notice = self._read("BRABCDACN\nOR1\n1,1690000000\n0\nComplement\nar\n2026 Não A Vista")
        self.assertIsNone(notice.events[0].payment_date)
        self.assertEqual(notice.events[0].amount, Decimal("1.169"))

    def test_instalments_go_to_the_row_they_add_up_to(self):
        _, notice = self._read(
            "BRABCDACN\nOR1\n0,4612000000\n0\nAnual 2025 Não A Vista 30/12/2026\n"
            "BRABCDACN\nOR1\n0,2690000000\n0\nAnual 2025 Não Parcelado\n"
            "BRABCDACN\nPR8\n0,3000000000\n0\nAnual 2025 Não Parcelado",
            "06/04/2027 0.07500000000\n06/07/2027 0.19400000000\n"
            "06/04/2027 0.10000000000\n06/07/2027 0.20000000000",
        )
        self.assertEqual(
            [(e.isin, str(e.payment_date), float(e.amount)) for e in notice.events],
            [
                (_ON, "2026-12-30", 0.4612),
                (_ON, "2027-04-06", 0.075),
                (_ON, "2027-07-06", 0.194),
                (_PN, "2027-04-06", 0.1),
                (_PN, "2027-07-06", 0.2),
            ],
        )

    def test_a_row_that_cannot_be_read_fails_the_whole_notice(self):
        with self.assertRaises(MarketDataError):
            self._read(
                "BRABCDACN\nOR1\n0,1198248599\n6\nAnual 2026 Não A Vista 26/11/2026\n"
                "BRABCDACN\nPR8\n0,11\nAnual 2026 Não A Vista 26/11/2026"
            )

    def test_other_documents_and_broken_pdfs_are_domain_errors(self):
        with self.assertRaises(MarketDataError):
            cvm.parse_notice_text("Ata da assembleia")
        with self.assertRaises(MarketDataError):
            cvm.parse_notice(b"%PDF-1.4 truncado")


class CvmSourceTests(unittest.TestCase):
    _LINK = "https://www.rad.cvm.gov.br/ENET/frmDownloadDocumento.aspx?Tela=ext&numProtocolo={}"

    generated = (2026, 12, 29, 7, 0, 0)

    def _index(self, rows):
        header = "CNPJ_Companhia;Categoria;Data_Entrega;Link_Download"
        table = "\n".join([header, *(";".join(row) for row in rows)]).encode("latin-1")
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr(zipfile.ZipInfo("ipe.csv", self.generated), table)
        return archive.getvalue()

    def _fetch(self, rows, documents, versions):
        """``documents``: answers by protocol, in order. ``versions``: parsed by content."""
        self.asked = []

        def handler(request):
            if request.url.host == "dados.cvm.gov.br":
                return httpx.Response(200, content=self._index(rows))
            protocol = request.url.params["numProtocolo"]
            self.asked.append((protocol, request.headers.get("cookie")))
            return httpx.Response(
                200, content=documents[protocol].pop(0), headers={"set-cookie": "server=1"}
            )

        with (
            patch.object(cvm, "date", wraps=date) as today,
            patch.object(cvm.time, "sleep"),
            patch.object(cvm, "parse_notice", side_effect=versions.__getitem__),
        ):
            today.today.return_value = _TODAY
            source = cvm.CvmPayoutNotices(_client(handler), ["11222333000181"])
            return source.fetch_notices(date(2026, 12, 29))

    def _row(self, protocol, cnpj="11.222.333/0001-81", delivered="2026-12-22", **changes):
        values = {"category": "Relatório Proventos", "link": self._LINK.format(protocol)} | changes
        return cnpj, values["category"], delivered, values["link"]

    def test_only_recent_notices_of_followed_companies_from_the_cvm_site(self):
        rows = [
            self._row("1"),
            self._row("2", cnpj="99.999.999/0001-99"),
            self._row("3", delivered="2026-11-01"),
            self._row("4", category="Fato Relevante"),
            self._row("5", link="https://outro.test/?numProtocolo=5"),
        ]
        batch = self._fetch(rows, {"1": [b"%PDF a"]}, {b"%PDF a": (1, Notice("100", ()))})
        self.assertEqual([protocol for protocol, _ in self.asked], ["1"])
        self.assertEqual([notice.ref for notice in batch.notices], ["100"])

    def test_index_already_read_is_not_read_again(self):
        self.generated = (2026, 12, 27, 7, 0, 0)
        self.assertEqual(self._fetch([self._row("1")], {}, {}), NoticeBatch())
        self.assertEqual(self.asked, [])

    def test_empty_page_is_retried_in_a_new_session(self):
        batch = self._fetch(
            [self._row("1")],
            {"1": [b"<html>", b"%PDF a"]},
            {b"%PDF a": (1, Notice("100", ()))},
        )
        self.assertEqual(self.asked, [("1", None), ("1", None)])
        self.assertEqual(batch.failed, [])

    def test_document_that_never_comes_is_reported(self):
        batch = self._fetch([self._row("1")], {"1": [b"<html>"] * 15}, {})
        self.assertEqual((batch.notices, batch.failed), ([], ["1"]))

    def test_amendment_replaces_the_previous_version_in_any_order(self):
        old, new = Notice("100", ()), Notice("100", (_event(),))
        batch = self._fetch(
            [self._row("2"), self._row("1")],
            {"1": [b"%PDF old"], "2": [b"%PDF new"]},
            {b"%PDF old": (1, old), b"%PDF new": (2, new)},
        )
        self.assertEqual(batch.notices, [new])


_FNET_FORM = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<DadosEconomicoFinanceiros><InformeRendimentos><Provento>
<CodISIN>BRFUNDCTF004</CodISIN><CodNegociacao>FUND11 </CodNegociacao>
<Rendimento><DataBase>2026-12-17</DataBase><ValorProvento>7.72205773</ValorProvento>
<DataPagamento>2026-12-28</DataPagamento></Rendimento>
<Amortizacao tipo="Parcial"><DataBase>2026-12-17</DataBase><ValorProvento>4.5</ValorProvento>
<DataPagamento/></Amortizacao>
</Provento></InformeRendimentos></DadosEconomicoFinanceiros>"""


class FnetTests(unittest.TestCase):
    def test_income_and_amortization_of_the_same_notice(self):
        notice = fnet.parse_notice("7", _FNET_FORM.encode())
        income, amortization = notice.events
        self.assertEqual((income.isin, income.symbol), (_FII, "FUND11"))
        self.assertEqual(
            (income.event_type, income.amount, income.payment_date),
            (EventType.INCOME, Decimal("7.72205773"), date(2026, 12, 28)),
        )
        self.assertEqual(amortization.event_type, EventType.AMORTIZATION)
        self.assertIsNone(amortization.payment_date)

    def test_xml_entities_are_refused(self):
        attack = b'<!DOCTYPE x [<!ENTITY a SYSTEM "file:///etc/passwd">]><Provento>&a;</Provento>'
        with self.assertRaisesRegex(MarketDataError, "XML"):
            fnet.parse_notice("7", attack)

    def test_missing_date_is_a_domain_error(self):
        with self.assertRaises(MarketDataError):
            fnet.parse_notice("7", _FNET_FORM.replace("2026-12-17", "").encode())

    def test_replaced_and_cancelled_notices_are_reported_as_withdrawn(self):
        rows = [
            {"id": 9, "dataEntrega": "29/12/2026 16:44", "situacaoDocumento": "A"},
            {"id": 8, "dataEntrega": "21/12/2026 10:00", "situacaoDocumento": "I"},
            {"id": 7, "dataEntrega": "20/12/2026 10:00", "situacaoDocumento": "C"},
            {"id": 6, "dataEntrega": "19/12/2026 10:00", "situacaoDocumento": "A"},
        ]
        downloaded = []

        def handler(request):
            if "downloadDocumento" in request.url.path:
                downloaded.append(request.url.params["id"])
                return httpx.Response(200, text=_FNET_FORM)
            return httpx.Response(200, json={"data": rows})

        batch = fnet.FnetPayoutNotices(_client(handler), pause=0).fetch_notices(date(2026, 12, 29))
        self.assertEqual(downloaded, ["9"])  # o 6 já foi lido em outro dia
        self.assertEqual(batch.withdrawn, {"8", "7"})


class DownloadLimitTests(unittest.TestCase):
    def test_file_above_the_limit_is_refused(self):
        client = _client(lambda _request: httpx.Response(200, content=b"x" * 11))
        with self.assertRaisesRegex(MarketDataError, "grande demais"):
            get_bytes(client, "https://source.test/x", max_bytes=10)


class B3RegistryTests(unittest.TestCase):
    def _registry(self, answers):
        self.calls = []

        def handler(request):
            *_, name, query = request.url.path.split("/")
            self.calls.append(name)
            query = json.loads(base64.b64decode(query))
            return httpx.Response(200, json=answers[name](query))

        return B3Registry(_client(handler))

    def _payout(self, **changes):
        return {
            "isinCode": _ON,
            "paymentDate": "22/02/2027",
            "rate": "1.234,59366387000",
            "approvedOn": "02/12/2026",
            "label": "JRS CAP PROPRIO",
            "lastDatePrior": "21/12/2026",
        } | changes

    def _with(self, *payouts, company="0"):
        return {
            "GetListedSupplementCompany": lambda _q: [
                {"codeCVM": company, "cashDividends": list(payouts)}
            ]
        }

    def test_payouts(self):
        rows = [
            self._payout(),
            self._payout(paymentDate="31/12/9999", label="OUTRO"),
            self._payout(rate="0,00000000000"),
        ]
        known, undefined = self._registry(self._with(*rows)).fetch_events("ABCD3")
        self.assertEqual(
            (known.event_type, known.amount), (EventType.JCP, Decimal("1234.59366387"))
        )
        self.assertEqual(known.record_date, date(2026, 12, 21))
        self.assertIsNone(undefined.payment_date)
        self.assertEqual(undefined.event_type, EventType.UNSPECIFIED)

    def _splits(self, *rows):
        """``rows``: label, factor and other changes, written as the exchange does."""
        listed = [
            {
                "assetIssued": _ON,
                "isinCode": _ON,
                "factor": factor,
                "label": label,
                "approvedOn": "02/12/2026",
                "lastDatePrior": "23/12/2026",
            }
            | changes
            for label, factor, changes in ((*row, {})[:3] for row in rows)
        ]
        answer = {"GetListedSupplementCompany": lambda _q: [{"stockDividends": listed}]}
        return [
            (split.kind.value, split.ratio, split.ex_date)
            for split in self._registry(answer).fetch_splits("ABCD3")
        ]

    def test_factor_means_a_percentage_added_or_the_new_total(self):
        ex_date = date(2026, 12, 28)  # a data-com é 23/12, e 24 e 25 não têm pregão
        for label, factor, expected in (
            ("DESDOBRAMENTO", "1.900,00000000000", ("split", Decimal(20))),
            ("GRUPAMENTO", "0,10000000000", ("reverse_split", Decimal("0.1"))),
            ("BONIFICACAO", "3,00000000000", ("bonus", Decimal("1.03"))),
        ):
            self.assertEqual(self._splits((label, factor)), [(*expected, ex_date)])

    def test_reverse_split_followed_by_a_split_on_the_same_day_is_one_change(self):
        both = [("DESDOBRAMENTO", "7.900,00"), ("GRUPAMENTO", "0,025")]
        self.assertEqual(self._splits(*both), [("split", Decimal(2), date(2026, 12, 28))])
        # Só elimina frações: quem tem unidades inteiras continua com as mesmas.
        self.assertEqual(self._splits(("DESDOBRAMENTO", "9.900,00"), ("GRUPAMENTO", "0,01")), [])

    def test_what_does_not_change_the_units_of_the_asset_is_ignored(self):
        rows = [
            ("RESG TOTAL RV", "100,00"),
            ("CIS RED CAP", "100,00"),
            ("BONIFICACAO", "26,28", {"assetIssued": _PN}),
            ("DESDOBRAMENTO", "100,00", {"lastDatePrior": "25/04/2008"}),
        ]
        self.assertEqual(self._splits(*rows), [])

    def test_asset_the_exchange_does_not_list_has_no_payouts(self):
        registry = self._registry({"GetListedSupplementCompany": lambda _q: []})
        self.assertEqual(registry.fetch_events("LFTS11"), [])

    def test_company_profile_and_one_request_per_issuer(self):
        detail = {
            "industryClassification": "Petróleo. Gás e Biocombustíveis / Outro / Outro",
            "cnpj": "7859971000130",
            "otherCodes": [{"code": "ABCD3", "isin": _ON}, {"code": "ABCD4", "isin": _PN}],
        }
        registry = self._registry(self._with(company="9512") | {"GetDetail": lambda _q: detail})
        self.assertEqual(
            registry.fetch_profile("ABCD4", AssetClass.STOCK),
            AssetProfile(_PN, "Petróleo, Gás e Biocombustíveis", "07859971000130"),
        )
        registry.fetch_events("ABCD3")
        self.assertEqual(self.calls.count("GetListedSupplementCompany"), 1)

    def test_foreign_company_has_no_sector(self):
        detail = {
            "industryClassification": "Não Classificados / Não Classificado / Não Classificados",
            "cnpj": None,
            "otherCodes": [{"code": "ABCD34", "isin": "BRABCDBDR004"}],
        }
        registry = self._registry(self._with(company="50024") | {"GetDetail": lambda _q: detail})
        self.assertEqual(
            registry.fetch_profile("ABCD34", AssetClass.BDR), AssetProfile("BRABCDBDR004")
        )

    def test_fund_isin_comes_from_the_quota_not_from_the_receipt(self):
        registry = self._registry(
            self._with(
                self._payout(isinCode="BRFUNDR26M17", lastDatePrior="30/12/2026"),
                self._payout(isinCode=_FII),
            )
        )
        self.assertEqual(registry.fetch_profile("FUND11", AssetClass.FII), AssetProfile(_FII))


class LinkTests(unittest.TestCase):
    _ASSETS = [
        {"id": 3, "symbol": "ABCD3", "isin": _ON},
        {"id": 4, "symbol": "ABCD4", "isin": None},
        {"id": 11, "symbol": "ABCD11", "isin": None},
        {"id": 20, "symbol": "FUND11", "isin": None},
        # Mudou de código, mas o ISIN continua com o nome antigo.
        {"id": 30, "symbol": "NOVA3", "isin": "BRVELHACNOR7"},
    ]

    def _find(self, isin=None, symbol=None):
        return AssetLinker(self._ASSETS).find(_event(isin=isin, symbol=symbol))

    def test_common_preferred_and_unit_are_different_assets(self):
        self.assertEqual([self._find(isin) for isin in (_ON, _PN, _UNIT)], [3, 4, 11])
        self.assertEqual(self._find("BRABCDUNT006"), 11)

    def test_renamed_company_is_found_by_isin(self):
        self.assertEqual(self._find("BRVELHACNOR7"), 30)

    def test_fund_is_found_by_symbol(self):
        self.assertEqual(self._find("BRFUNDCTF012", "FUND11"), 20)

    def test_receipts_debentures_and_unknown_assets_are_ignored(self):
        self.assertIsNone(self._find("BRFUNDR26M17", "FUND13"))
        self.assertIsNone(self._find("BRABCDDBS043"))
        self.assertIsNone(self._find("BRABCDACNPA2"))
        self.assertIsNone(self._find())


class MergeTests(unittest.TestCase):
    def _merge(self, official, notices, stored=()):
        merged = merge(official, notices, list(stored), _TODAY)
        return sorted((e.source, float(e.amount)) for e in merged)

    def test_exchange_replaces_the_notice_of_the_same_decision(self):
        # O valor mudou depois do aviso: não são dois proventos.
        self.assertEqual(self._merge([_event("0.32")], [_notice_event("0.34")]), [("b3", 0.32)])

    def test_two_decisions_with_the_same_record_date_are_both_kept(self):
        other = _notice_event("0.80", approved_on=date(2026, 12, 18))
        self.assertEqual(self._merge([_event("0.02")], [other]), [("b3", 0.02), ("cvm", 0.8)])

    def test_fund_notice_has_no_approval_date_to_compare(self):
        notice = _notice_event("0.11", source="fnet", approved_on=None)
        self.assertEqual(self._merge([_event("0.11")], [notice]), [("b3", 0.11)])

    def test_two_instalments_of_the_same_amount_are_two_payouts(self):
        rows = [_event("0.35"), _event("0.35", payment=date(2027, 3, 22))]
        self.assertEqual(len(self._merge(rows, [])), 2)
        self.assertEqual(len(self._merge([rows[0], rows[0]], [])), 1)

    def test_notice_the_exchange_never_listed_is_dropped_after_the_deadline(self):
        recent = _notice_event("0.1", record=date(2026, 12, 22))
        cancelled = _notice_event("0.2", record=date(2026, 11, 3))
        self.assertEqual(self._merge([], [recent, cancelled]), [("cvm", 0.1)])
        # Sem resposta da B3 não dá para concluir nada.
        self.assertEqual(len(self._merge(None, [recent, cancelled])), 2)

    def test_what_left_the_exchange_period_is_kept_and_what_it_removed_is_not(self):
        old, removed = _event("0.5", record=date(2025, 6, 2)), _event("0.7")
        self.assertEqual(
            self._merge([_event("0.9")], [], [old, removed]), [("b3", 0.5), ("b3", 0.9)]
        )
        self.assertEqual(self._merge(None, [], [old, removed]), [("b3", 0.5), ("b3", 0.7)])

    def test_empty_answer_does_not_erase_recent_payouts(self):
        self.assertEqual(self._merge([], [], [_event("0.7")]), [("b3", 0.7)])


class CalendarTests(unittest.TestCase):
    def test_ex_date_skips_weekends_and_holidays(self):
        self.assertEqual(next_session(date(2026, 12, 23)), date(2026, 12, 28))
        self.assertIsNone(next_session(date(2014, 11, 14)))
        self.assertIsNone(next_session(date(2099, 1, 1)))

    def test_closes_are_in_utc_and_reach_the_future(self):
        closes = session_closes()
        self.assertNotIn(date(2026, 12, 25), closes)
        self.assertEqual(closes[date(2026, 12, 28)].utcoffset().total_seconds(), 0)
        self.assertGreater(max(closes), _TODAY)


class FakeEvents:
    """In-memory table with the behaviour of the repository."""

    def __init__(self):
        self.rows = {}

    def by_asset(self):
        return {asset: dict(enumerate(events)) for asset, events in self.rows.items()}

    def replace(self, _stored, events):
        self.rows |= events
        return 0, 0


class IngestEventsTests(unittest.TestCase):
    def setUp(self):
        self.repo, self.splits_repo = FakeEvents(), MagicMock()
        self.splits_repo.replace.return_value = 0

    def _run(self, official, batch=None, notices_error=None, splits=()):
        registry = MagicMock(source="b3")
        registry.fetch_events.side_effect = official if callable(official) else lambda _s: official
        registry.fetch_splits.side_effect = splits if callable(splits) else lambda _s: list(splits)
        source = MagicMock(source="cvm")
        source.fetch_notices.return_value = batch or NoticeBatch()
        source.fetch_notices.side_effect = notices_error
        assets = MagicMock()
        assets.list_active.return_value = [
            {"id": 3, "symbol": "ABCD3", "isin": _ON},
            {"id": 4, "symbol": "ABCD4", "isin": _PN},
        ]
        return ingest_events(
            registry, [source], assets, self.repo, self.splits_repo, _TODAY, _TODAY, pause=0
        )

    def _stored(self, asset_id=3):
        return [(e.source, float(e.amount)) for e in self.repo.rows[asset_id]]

    def test_each_share_class_gets_its_own_payout(self):
        self._run([_event("0.10"), _event("0.11", isin=_PN)])
        self.assertEqual((self._stored(3), self._stored(4)), ([("b3", 0.1)], [("b3", 0.11)]))
        self.assertEqual(self.repo.rows[3][0].ex_date, date(2026, 12, 22))

    def test_amended_notice_replaces_what_the_old_one_said(self):
        record = date(2027, 1, 4)
        self._run([], NoticeBatch([Notice("100", (_notice_event("0.4", record),))]))
        self._run([], NoticeBatch([Notice("100", (_notice_event("0.3", date(2027, 1, 5)),))]))
        self.assertEqual(self._stored(), [("cvm", 0.3)])

    def test_withdrawn_notice_disappears(self):
        self._run([], NoticeBatch([Notice("100", (_notice_event("0.4"),))]))
        self._run([], NoticeBatch(withdrawn={"100"}))
        self.assertEqual(self._stored(), [])

    def test_notice_survives_until_the_exchange_lists_it(self):
        self._run([], NoticeBatch([Notice("100", (_notice_event("0.4"),))]))
        self._run([])
        self.assertEqual(self._stored(), [("cvm", 0.4)])
        self._run([_event("0.4")])
        self.assertEqual(self._stored(), [("b3", 0.4)])

    def test_unread_notices_are_a_problem_only_when_none_was_read(self):
        partial = NoticeBatch([Notice("100", ())], failed=["a", "b", "c"])
        report = self._run([], partial)
        self.assertEqual((report.problems, report.failed["cvm"]), ([], ["a", "b", "c"]))
        self.assertEqual(
            self._run([], NoticeBatch(failed=["a"])).problems, ["cvm: nenhum aviso lido"]
        )

    def test_source_outage_keeps_what_is_stored_and_is_reported(self):
        self._run([_event("0.1")])
        report = self._run(MagicMock(side_effect=MarketDataError("x")), None, MarketDataError("y"))
        self.assertEqual(self._stored(), [("b3", 0.1)])
        self.assertEqual(report.problems, ["cvm: MarketDataError", "b3: 2 falhas"])

    def test_each_share_class_gets_its_own_split(self):
        self._run([_event()], splits=[_split(), _split(isin=_PN, ratio=3)])
        self.splits_repo.replace.assert_called_once_with(
            {3: [_split()], 4: [_split(isin=_PN, ratio=3)]}, "b3"
        )

    def test_empty_answer_does_not_erase_splits(self):
        self._run([], splits=[])
        self.splits_repo.replace.assert_called_once_with({}, "b3")

    def test_unreadable_splits_do_not_stop_the_payouts(self):
        report = self._run([_event("0.1")], splits=MagicMock(side_effect=MarketDataError("x")))
        self.assertEqual(self._stored(), [("b3", 0.1)])
        self.assertEqual(report.problems, ["desdobramentos: 2 falhas"])


class CorporateEventsRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.supabase = MagicMock()
        self.table = self.supabase.table.return_value
        self.repo = CorporateEventsRepository(self.supabase)

    def _store(self, *rows):
        base = {
            "asset_id": 3,
            "event_type": "jcp",
            "amount": "0.500000000000",
            "record_date": "2026-12-21",
            "ex_date": None,
            "payment_date": "2027-02-22",
            "approved_on": "2026-12-02",
            "source": "b3",
            "source_ref": None,
        }
        page = self.table.select.return_value.order.return_value.range.return_value
        page.execute.return_value.data = [base | row for row in rows]
        return self.repo.by_asset()

    def test_same_payouts_write_and_delete_nothing(self):
        stored = self._store({"id": 1})
        wanted = _event("0.500000000000")
        self.assertEqual(self.repo.replace(stored, {3: [wanted]}), (0, 0))
        self.table.upsert.assert_not_called()
        self.table.delete.assert_not_called()

    def test_only_the_difference_is_written_and_then_deleted(self):
        stored = self._store({"id": 1}, {"id": 2, "payment_date": None})
        written = self.repo.replace(
            stored, {3: [_event("0.500000000000"), _event("0.600000000000")]}
        )
        self.assertEqual(written, (1, 1))
        row = self.table.upsert.call_args.args[0][0]
        self.assertEqual(
            (row["asset_id"], row["amount"], row["record_date"]),
            (3, "0.600000000000", "2026-12-21"),
        )
        self.assertNotIn("isin", row)
        self.table.delete.return_value.in_.assert_called_once_with("id", [2])


class SplitsRepositoryTests(unittest.TestCase):
    def test_only_the_difference_is_written_and_then_deleted(self):
        supabase = MagicMock()
        table = supabase.table.return_value
        query = table.select.return_value.order.return_value.order.return_value
        row = {"asset_id": 3, "kind": "split", "ratio": "2.000000000000", "source": "b3"}
        query.range.return_value.execute.return_value.data = [
            row | {"ex_date": "2026-12-28"},
            row | {"ex_date": "2026-11-03"},
            row | {"ex_date": "2026-11-03", "asset_id": 9},
        ]
        wanted = [_split(), _split(ex_date=date(2026, 12, 30), ratio="1.1")]
        self.assertEqual(SplitsRepository(supabase).replace({3: wanted}, "b3"), 1)
        ((written,), _options) = table.upsert.call_args
        self.assertEqual(
            written,
            [row | {"ex_date": "2026-12-30", "ratio": "1.1"}],
        )
        deleted = table.delete.return_value.eq
        deleted.assert_called_once_with("asset_id", 3)
        deleted.return_value.eq.assert_called_once_with("ex_date", "2026-11-03")


class MarketSessionsRepositoryTests(unittest.TestCase):
    def test_writes_only_what_changed_and_removes_cancelled_sessions(self):
        supabase = MagicMock()
        table = supabase.table.return_value
        page = table.select.return_value.eq.return_value.order.return_value.range.return_value
        page.execute.return_value.data = [
            {"session_date": "2026-12-28", "closes_at": "2026-12-28T21:00:00+00:00"},
            {"session_date": "2026-12-29", "closes_at": "2026-12-29T21:00:00+00:00"},
        ]
        close = datetime(2026, 12, 28, 21, tzinfo=timezone.utc)
        closes = {date(2026, 12, 28): close, date(2026, 12, 30): close.replace(day=30)}
        self.assertEqual(MarketSessionsRepository(supabase).sync("b3", closes), 2)
        rows = table.upsert.call_args.args[0]
        self.assertEqual([row["session_date"] for row in rows], ["2026-12-30"])
        deleted = table.delete.return_value.eq.return_value.in_
        deleted.assert_called_once_with("session_date", ["2026-12-29"])


class MissingTableJobTests(unittest.TestCase):
    def _run(self, code):
        import jobs

        error = APIError({"code": code, "message": "Could not find market_sessions"})
        with (
            patch.object(sys, "argv", ["jobs.py", "b3-events"]),
            patch.object(jobs, "setup_logging"),
            patch.object(jobs, "AssetsRepository"),
            patch.object(jobs, "IngestionRunsRepository") as runs,
            patch.object(jobs, "MarketSessionsRepository") as sessions,
            patch.object(jobs, "build_http_client") as http,
            self.assertLogs("jobs", "WARNING") as logs,
        ):
            sessions.return_value.sync.side_effect = error
            exit_code = jobs.main()
        http.assert_not_called()
        runs.return_value.record.assert_not_called()
        return exit_code, logs.output[0]

    def test_before_the_migration_the_job_warns_and_ends_well(self):
        exit_code, log = self._run("PGRST205")
        self.assertEqual(exit_code, 0)
        self.assertTrue(log.startswith("WARNING"))
        self.assertIn("20261230090000_b3_corporate_events_and_sessions.sql", log)

    def test_any_other_database_error_is_still_a_failure(self):
        self.assertEqual(self._run("42501")[0], 1)


if __name__ == "__main__":
    unittest.main()
