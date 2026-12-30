"""Registry of investment funds and the quotas of the funds people have."""

import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

from app.market_data.models import MarketDataError
from app.market_data.ports import FundsProvider
from app.repositories.fund_quotes_repository import FundQuotesRepository

logger = logging.getLogger(__name__)

# Os arquivos mensais da CVM começam aqui; antes, só há anuais.
_FIRST_MONTH = date(2021, 1, 1)
# Cada mês tem cerca de 11 MB: história longa chega em mais de uma rodada.
_MAX_MONTHS = 14
# Folga para haver uma cota antes do primeiro movimento.
_LOOKBACK = timedelta(days=10)
# O arquivo do mês novo só aparece depois do primeiro dia útil.
_NEW_MONTH_DELAY = 7


@dataclass(slots=True)
class FundsReport:
    held: int = 0
    registry_written: int = 0
    quotes_written: int = 0
    months: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)  # CNPJ sem nenhuma cota no mês atual
    problems: list[str] = field(default_factory=list)


def ingest_funds(
    provider: FundsProvider, repo: FundQuotesRepository, today: date, last_success: date | None
) -> FundsReport:
    """Bring the registry and the quotas up to date.

    CVM rewrites the files of this month and of the previous one every day, so both are read
    again. Older months are read once for each fund.
    """
    report = FundsReport()
    try:
        report.registry_written = repo.sync_registry(provider.list_funds())
    except MarketDataError as error:
        logger.error("Cadastro de fundos falhou: %s", error)
        report.problems.append(f"cadastro: {error}")
    held = repo.held()
    report.held = len(held)
    if not held:
        return report

    current = today.replace(day=1)
    collected = repo.quotes_since(held)
    wanted = _months_to_read(held, collected, current, last_success)
    found_now: set[str] = set()
    failed: set[str] = set()
    for month in sorted(wanted, reverse=True)[:_MAX_MONTHS]:
        cnpjs = wanted[month]
        try:
            quotes = provider.fetch_quotes(month, cnpjs)
        except MarketDataError as error:
            if month == current and today.day <= _NEW_MONTH_DELAY:
                logger.warning("Cotas de %s ainda não publicadas.", f"{month:%Y-%m}")
                continue
            logger.error("Cotas de %s falharam: %s", f"{month:%Y-%m}", error)
            report.problems.append(f"{month:%Y-%m}: {error}")
            failed |= cnpjs
            continue
        report.quotes_written += repo.upsert_quotes(quotes)
        report.months.append(f"{month:%Y-%m}")
        if month == current:
            found_now = {quote.cnpj for quote in quotes}
            report.missing = sorted(cnpjs - found_now)
        # Um mês que falhou fica para a próxima rodada, com tudo o que vem antes dele.
        older = {c for c in cnpjs - failed if collected.get(c) is None or month < collected[c]}
        if older and month != current:
            repo.set_quotes_since(older, month)
    return report


def _months_to_read(
    held: dict[str, date],
    collected: dict[str, date | None],
    current: date,
    last_success: date | None,
) -> dict[date, set[str]]:
    """Funds to look for in the file of each month."""
    recent = _previous(current)
    if last_success:
        # Depois de uma parada, relê desde o mês em que ela começou.
        recent = min(recent, last_success.replace(day=1))
    wanted: dict[date, set[str]] = defaultdict(set)
    for cnpj, first_day in held.items():
        oldest = max((first_day - _LOOKBACK).replace(day=1), _FIRST_MONTH)
        month = current
        while month >= min(oldest, recent):
            is_missing = collected.get(cnpj) is None or month < collected[cnpj]
            if month >= recent or is_missing:
                wanted[month].add(cnpj)
            month = _previous(month)
    return wanted


def _previous(month: date) -> date:
    return (month - timedelta(days=1)).replace(day=1)
