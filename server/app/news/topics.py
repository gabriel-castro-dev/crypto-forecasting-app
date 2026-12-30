"""What subject a headline is about, by the words of its title.

The words, the order of the rules and what each label usually affects are in
``config/topics.yml``.
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum


class NewsTopic(StrEnum):
    MARKET_CLOSE = "market_close"
    PAYOUTS = "payouts"
    COMPANIES = "companies"
    ANALYSTS = "analysts"
    ECONOMY = "economy"
    WORLD = "world"
    TAX = "tax"


# Os que valem mais que "é sobre a empresa" quando o título cita um ativo acompanhado.
_ALSO_ABOUT_A_COMPANY = {
    NewsTopic.ANALYSTS,
    NewsTopic.MARKET_CLOSE,
    NewsTopic.TAX,
    NewsTopic.PAYOUTS,
}


@dataclass(frozen=True, slots=True)
class Label:
    """One word that tells headlines of a wide topic apart, as "Juros".

    The other fields are what usually feels it: classes, sectors and symbols of assets, and
    kinds and indexes of fixed income papers.
    """

    id: str
    name: str
    classes: frozenset[str] = frozenset()
    sectors: frozenset[str] = frozenset()
    symbols: frozenset[str] = frozenset()
    kinds: frozenset[str] = frozenset()
    indexers: frozenset[str] = frozenset()


class TopicRules:
    """
    Attributes:
        labels: Every label by id.
    """

    def __init__(self, config: Mapping):
        """
        Args:
            config: Content of ``config/topics.yml``.
        """
        groups = {name: _one_of(words) for name, words in config["groups"].items()}
        self._left_out = _whole(_one_of(config["left_out"]))
        self._rules = [
            (
                NewsTopic(rule["topic"]),
                [
                    _whole(_one_of(rule["any"])),
                    *(
                        _whole(rf"{groups[first]}(?:\s+\S+)?\s+{groups[second]}")
                        for first, second in rule.get("followed", [])
                    ),
                ],
                [
                    (_whole(groups[one]), _whole(groups[other]))
                    for one, other in rule.get("together", [])
                ],
            )
            for rule in config["rules"]
        ]
        self.labels = {
            entry["id"]: Label(
                entry["id"],
                entry["name"],
                **{key: frozenset(values) for key, values in entry.get("affects", {}).items()},
            )
            for entry in config["labels"]
        }
        self._label_rules = [
            (
                self.labels[entry["id"]],
                {NewsTopic(topic) for topic in entry["topics"]},
                _whole(_one_of(entry["any"])) if "any" in entry else re.compile(""),
            )
            for entry in config["labels"]
        ]

    def topic_of(self, title: str, about_company: bool = False) -> NewsTopic | None:
        """Subject of ``title``; ``None`` when it is not worth keeping.

        Args:
            about_company: The title names a followed asset. It is then always worth keeping.
        """
        text = _plain(title)
        if not self._left_out.search(text):
            for topic, patterns, pairs in self._rules:
                if about_company and topic not in _ALSO_ABOUT_A_COMPANY:
                    continue
                if any(pattern.search(text) for pattern in patterns) or any(
                    one.search(text) and other.search(text) for one, other in pairs
                ):
                    return topic
        return NewsTopic.COMPANIES if about_company else None

    def label_of(self, title: str, topic: NewsTopic | None) -> Label | None:
        """The label of a headline of ``topic``; ``None`` in the topics that have none."""
        text = _plain(title)
        for label, topics, pattern in self._label_rules:
            if topic in topics and pattern.search(text):
                return label
        return None


def _plain(text: str) -> str:
    """Lower case and without accents."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _one_of(expressions: Iterable[str]) -> str:
    ordered = sorted((_plain(each) for each in expressions), key=len, reverse=True)
    return f"(?:{'|'.join(re.escape(each).replace(r'\*', r'\w*') for each in ordered)})"


def _whole(expression: str) -> re.Pattern:
    return re.compile(rf"(?<![\w-]){expression}(?![\w-])")
