"""What the person has that usually feels each subject of the news."""

from collections.abc import Collection, Iterable

from app.news.topics import Label
from app.portfolio.off_exchange import OffExchangeClass
from app.schemas.fixed_income import PaperOut
from app.schemas.news import LabelEffectOut, NewsLabelOut


def effects_on(
    labels: Iterable[Label], assets: Collection[dict], papers: Collection[PaperOut]
) -> list[LabelEffectOut]:
    """Labels that match something of the person, by the fixed table of ``topics.yml``.

    Args:
        assets: Registry rows of what is held on the exchange.
        papers: Fixed income still held.
    """
    found = []
    for label in labels:
        symbols = sorted(
            asset["symbol"]
            for asset in assets
            if asset["asset_class"] in label.classes
            or asset["symbol"] in label.symbols
            or asset.get("sector") in label.sectors
        )
        names = [
            paper.name
            for paper in papers
            if OffExchangeClass.FIXED_INCOME in label.classes
            or paper.kind in label.kinds
            or paper.indexer in label.indexers
        ]
        if symbols or names:
            word = NewsLabelOut(id=label.id, name=label.name)
            found.append(
                LabelEffectOut(label=word, symbols=symbols, papers=list(dict.fromkeys(names)))
            )
    return found
