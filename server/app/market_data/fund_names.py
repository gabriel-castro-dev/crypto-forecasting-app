"""Matches the short name a bank prints with the official name of the fund at CVM."""

import re
from collections.abc import Iterable, Mapping

from app.portfolio.b3_format import normalize

MAX_CANDIDATES = 5

# Palavras que quase todo fundo tem, inteiras ou abreviadas: não distinguem um do outro.
_GENERIC = frozenset(
    "a acoes ao as cic classe cota cotas cp da das de do dos e em fc fdo fi fia fic ficfi ficfia "
    "ficfif ficfim ficfirf fif fim financ financeira financeiro financeiros firf fundo fundos ie "
    "inv invest investimento investimentos lim limitada lp ltda mm mult multi multimercado o os "
    "resp responsabilidade rf rl subclasse unica".split()
)
# Só juntas não distinguem: "Carteira Crédito" e "Inflação Longa" são nomes próprios.
_GENERIC_PHRASES = re.compile(
    r"\b(?:cred\w* priv\w*|renda fixa|(?:longo|curto) prazo|invest\w* no exterior"
    r"|incent\w*(?: de)? invest\w* em infra\w*)"
)
_CLASS_WORDS = {
    "Ações": {"fia", "acoes", "ficfia"},
    "Multimercado": {"fim", "ficfim", "multimercado", "mult", "mm"},
    "Renda Fixa": {"rf", "firf", "ficfirf", "renda"},
}
_WORD = re.compile(r"[a-z0-9]+")


def search_key(name: str) -> str:
    """The words that tell a fund apart, in order: ``INTER DIVIDENDOS FIA`` → ``inter dividendos``."""
    words = _WORD.findall(_GENERIC_PHRASES.sub(" ", normalize(name)))
    return " ".join(dict.fromkeys(word for word in words if word not in _GENERIC))


def match_fund(name: str, funds: Iterable[Mapping]) -> tuple[dict | None, list[dict]]:
    """The fund called ``name``, when there is no doubt, and the closest ones when there is.

    Args:
        funds: Rows of the registry, with ``name``, ``search_key`` and ``fund_class``.
    """
    wanted = search_key(name).split()
    funds = [fund for fund in funds if _is_same_class(name, fund["fund_class"])]
    exact = [fund for fund in funds if wanted and fund["search_key"].split() == wanted]
    if len(exact) == 1:
        return exact[0], []
    scored = [(_similarity(wanted, fund["search_key"].split()), fund) for fund in funds]
    close = sorted(
        (pair for pair in scored if pair[0] >= 0.5), key=lambda pair: (-pair[0], pair[1]["name"])
    )
    return None, [fund for _, fund in close[:MAX_CANDIDATES]]


def _is_same_class(name: str, fund_class: str | None) -> bool:
    words = set(_WORD.findall(normalize(name)))
    hinted = {label for label, hints in _CLASS_WORDS.items() if words & hints}
    return not hinted or not fund_class or fund_class in hinted


def _similarity(wanted: list[str], found: list[str]) -> float:
    """Share of the words of ``wanted`` in ``found``; an abbreviation counts as the word."""
    if not wanted:
        return 0
    hits = sum(any(_is_abbreviation(a, b) for b in found) for a in wanted)
    # Entre dois que têm tudo, o de nome mais curto é o mais parecido.
    return hits / len(wanted) - 0.01 * max(len(found) - len(wanted), 0)


def _is_abbreviation(a: str, b: str) -> bool:
    return a == b or (min(len(a), len(b)) >= 3 and (b.startswith(a) or a.startswith(b)))
