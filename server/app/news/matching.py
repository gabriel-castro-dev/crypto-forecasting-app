"""Which assets and which subject a text is about."""

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping

from app.market_data.models import Market
from app.news.models import AssetKey, LinkedItem, NewsItem, NewsKind
from app.news.topics import NewsTopic, TopicRules

_CODE = re.compile(r"(?<![\w.-])[A-Z0-9]{5,8}(?!\w)")


class AssetMatcher:
    """Links items to followed assets by symbol, issuer or reviewed name.

    A filing is linked only by what identifies its issuer, never by its text.
    """

    def __init__(
        self,
        assets: Iterable[tuple[AssetKey, str | None]],
        names: Mapping,
        topics: TopicRules,
    ):
        """
        Args:
            assets: Followed assets, each with the CNPJ of its issuer when known.
            names: Content of ``config/aliases.yml``.
        """
        self._by_symbol: dict[str, AssetKey] = {}
        self._by_root: dict[str, list[AssetKey]] = defaultdict(list)
        self._by_cnpj: dict[str, list[AssetKey]] = defaultdict(list)
        for key, cnpj in assets:
            self._by_symbol[key.symbol] = key
            if key.market is Market.B3:
                self._by_root[key.symbol[:4]].append(key)
                if cnpj:
                    self._by_cnpj[cnpj].append(key)
        self._ignored = _any_of(names["ignore"])
        self._names = self._build_names(names)
        self._name_pattern = _any_of(self._names)
        self._crypto_terms = _any_of(names["crypto_terms"], re.IGNORECASE)
        self._topics = topics

    def link(self, item: NewsItem) -> LinkedItem | None:
        """The item with its assets; ``None`` when it is not worth keeping."""
        if item.kind is NewsKind.FILING:
            assets = {key: "root" for key in self._by_root.get(item.issuer_root or "", [])}
            assets |= {key: "cnpj" for key in self._by_cnpj.get(item.issuer_cnpj or "", [])}
            return LinkedItem(item, Market.B3, assets) if assets else None

        assets = {}
        for found in self._name_pattern.finditer(self._ignored.sub("|", item.title)):
            assets |= {key: "name" for key in self._names[found[0]]}
        for code in _CODE.findall(item.title):
            if code in self._by_symbol:
                assets[self._by_symbol[code]] = "symbol"
        about_company = any(key.market is Market.B3 for key in assets)
        topic = self._topics.topic_of(item.title, about_company)
        # O mais específico primeiro: "Bitcoin cai com juros" é de cripto. O resumo do pregão
        # que cita o Bitcoin continua sendo da bolsa.
        is_crypto = assets or self._crypto_terms.search(item.title)
        if is_crypto and not about_company and topic is not NewsTopic.MARKET_CLOSE:
            return LinkedItem(item, Market.CRYPTO, assets)
        if topic is None:
            return None
        label = self._topics.label_of(item.title, topic)
        return LinkedItem(item, Market.B3, assets, topic, label and label.id)

    def _build_names(self, config: Mapping) -> dict[str, list[AssetKey]]:
        """Every expression to look for, with the assets it stands for."""
        found: dict[str, list[AssetKey]] = {}
        for market in Market:
            for code, spellings in config[market].items():
                if market is Market.B3:
                    keys = self._by_root.get(code, [])
                else:
                    keys = [self._by_symbol[code]] if code in self._by_symbol else []
                for name in spellings.get("names", []):
                    found[name] = keys
                for name in spellings.get("careful", []):
                    for word in config["before"]:
                        found[f"{word} {name}"] = keys
                        found[f"{word[0].upper()}{word[1:]} {name}"] = keys
                    for word in config["after"]:
                        found[f"{name} {word}"] = keys
        return found


def _any_of(expressions: Iterable[str], flags: int = 0) -> re.Pattern:
    """Whole-word search that prefers the longest expression."""
    ordered = sorted(expressions, key=len, reverse=True)
    return re.compile(rf"(?<![\w-])(?:{'|'.join(map(re.escape, ordered))})(?![\w-])", flags)
