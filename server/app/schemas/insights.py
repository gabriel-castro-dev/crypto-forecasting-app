"""Schemas for model-generated insights (the home page's daily reading)."""

from datetime import datetime

from pydantic import BaseModel

from app.market_data.models import Market


class DailyReadingOut(BaseModel):
    """One generated market reading, the same for every user.

    Attributes:
        market: Market the reading is about.
        date: Day the reading refers to (``YYYY-MM-DD``): the UTC day in crypto, the last
            closed session on B3.
        generated_at: When the text was generated.
        model: Model slug that actually produced the text (post-fallback).
        text: The reading itself, in pt-BR, grounded on the day's numbers.
        disclaimer: Fixed sentence every forecast surface must show.
    """

    market: Market = Market.CRYPTO  # leituras gravadas antes da B3 não têm o campo
    date: str
    generated_at: datetime
    model: str
    text: str
    disclaimer: str
