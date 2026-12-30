"""Offline tests for the B3 daily reading: numbers sent, text gate and cache."""

import unittest
from unittest.mock import MagicMock, patch

from test_insights import _ENV, _service

from app.clients.llm_gateway import LlmGatewayError
from app.services import insights_service
from app.services.insights_service import B3InsightsService, InsightsUnavailableError
from config import get_settings

_GOOD = (
    "No pregão de 29/12, 3 dos 6 ativos acompanhados subiram e 2 caíram. "
    "A maior alta foi de SOBE3, com 4,50%."
)


def _rows():
    def row(symbol, change, volume, day="2026-12-29"):
        return {
            "symbol": symbol,
            "name": f"Empresa {symbol[:4]}",
            "asset_class": "stock",
            "trade_date": day,
            "change_pct": change,
            "financial_volume": volume,
        }

    return [
        row("SOBE3", 4.5, 1_234_000_000.0),
        row("ALTA3", 1.25, 50_000_000.0),
        row("UMPO3", 0.5, 2_000_000.0),
        row("IGUA3", 0.0, 3_000_000.0),
        row("CAIU3", -2.1, 80_000_000.0),
        row("MICO3", -30.0, 5_000.0),  # quase sem negócio: não vira destaque
        row("PARO3", 9.99, 9e9, day="2026-11-03"),
    ]


class B3ReadingTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict("os.environ", _ENV)
        environment.start()
        self.addCleanup(environment.stop)
        for clear in (
            get_settings.cache_clear,
            insights_service._cache.clear,
            insights_service._retry_at.clear,
        ):
            clear()
            self.addCleanup(clear)

    def _service(self, rows=None, text=_GOOD, ibov=None, stored=None):
        _, _, self.document = _service(firestore_stored=stored)
        self.firestore = MagicMock()
        self.firestore.collection.return_value.document.return_value = self.document
        summaries, benchmarks, self.client = MagicMock(), MagicMock(), MagicMock()
        summaries.list_market.return_value = _rows() if rows is None else rows
        benchmarks.query.return_value = ibov or []
        # O gateway de verdade só devolve texto que passou no validador.
        self.client.complete.side_effect = self._complete(text)
        return B3InsightsService(summaries, benchmarks, self.client, self.firestore)

    @staticmethod
    def _complete(text):
        def complete(_attempts, *, system, user, validator):
            if not validator(text):
                raise LlmGatewayError("rejected")
            return text, "opencode-zen/x"

        return complete

    def _prompt(self):
        return self.client.complete.call_args.kwargs

    def test_model_receives_only_numbers_of_the_last_session(self):
        ibov = [{"date": "2026-12-29", "value": 101.0}, {"date": "2026-12-28", "value": 100.0}]
        self._service(ibov=ibov).get_daily_reading()
        context = self._prompt()["user"]
        self.assertIn("Pregão de 29/12", context)
        self.assertIn("Ativos acompanhados: 6. Subiram: 3. Caíram: 2. Sem variação: 1.", context)
        self.assertIn("Ibovespa: subiu 1,00%", context)
        self.assertIn("SOBE3 (Empresa SOBE) subiu 4,50%", context)
        self.assertIn("CAIU3 (Empresa CAIU) caiu 2,10%", context)
        self.assertIn("R$ 1.234 milhões", context)
        for absent in ("MICO3", "PARO3"):
            self.assertNotIn(absent, context)

    def test_index_from_another_day_is_left_out(self):
        ibov = [{"date": "2026-12-28", "value": 101.0}, {"date": "2026-12-23", "value": 100.0}]
        self._service(ibov=ibov).get_daily_reading()
        self.assertNotIn("Ibovespa", self._prompt()["user"])

    def test_prompt_is_about_b3_and_forbids_causes_and_advice(self):
        self._service().get_daily_reading()
        system = self._prompt()["system"]
        self.assertIn("B3", system)
        self.assertNotIn("cripto", system)
        self.assertIn("causa", system)

    def test_reading_is_stored_by_session_apart_from_crypto(self):
        service = self._service()
        reading = service.get_daily_reading()
        self.assertEqual((reading.market, reading.date), ("b3", "2026-12-29"))
        self.assertNotIn("previsões", reading.disclaimer)
        self.firestore.collection.return_value.document.assert_called_with("b3-2026-12-29")
        self.assertIs(service.get_daily_reading(), reading)
        self.client.complete.assert_called_once()

    def test_new_session_gets_a_new_reading(self):
        self._service().get_daily_reading()
        newer = [{**row, "trade_date": "2026-12-30"} for row in _rows()]
        text = "No pregão de 30/12, a maior alta foi de PARO3, com 9,99%, entre 7 ativos."
        reading = self._service(rows=newer, text=text).get_daily_reading()
        self.assertEqual(reading.date, "2026-12-30")

    def test_text_that_invents_or_advises_is_rejected(self):
        cases = {
            "número inventado": "A maior alta do dia foi de SOBE3, com 7,80% de ganho.",
            "causa": "SOBE3 subiu 4,50% por causa do resultado que a empresa divulgou.",
            "causa com verbo": "SOBE3 subiu 4,50%, impulsionada pelo humor do mercado.",
            "ordem": "SOBE3 subiu 4,50%. É uma boa hora para comprar a ação.",
            "imperativo": "SOBE3 subiu 4,50% no dia. Venda antes que o preço caia.",
        }
        for case, text in cases.items():
            with self.subTest(case=case), self.assertRaises(InsightsUnavailableError):
                self._service(text=text).get_daily_reading()
            self.document.set.assert_not_called()

    def test_without_prices_there_is_no_reading(self):
        with self.assertRaises(InsightsUnavailableError):
            self._service(rows=[]).get_daily_reading()


if __name__ == "__main__":
    unittest.main()
