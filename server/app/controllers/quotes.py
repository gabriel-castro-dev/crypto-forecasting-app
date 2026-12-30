"""Current prices of B3 assets, never stored."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.controllers.deps import CurrentQuotesDep, get_claims
from app.schemas.quotes import QuotesOut

router = APIRouter(
    prefix="/api/v1/quotes",
    tags=["quotes"],
    dependencies=[Depends(get_claims)],
)

# Duas chamadas à fonte, no pior caso.
_Symbols = Annotated[
    str,
    Query(
        pattern=r"^[A-Za-z0-9]{4,12}(,[A-Za-z0-9]{4,12}){0,39}$",
        description="Até 40 códigos separados por vírgula, ex.: PETR4,BOVA11",
    ),
]


@router.get("")
def list_quotes(quotes: CurrentQuotesDep, symbols: _Symbols) -> QuotesOut:
    """Preço atual de um ou mais ativos da B3, com o atraso da fonte.

    Volte a perguntar só depois de `refresh_in_seconds`. Se a fonte não responder, vem o último
    fechamento, com `kind=close`. Preço de cripto não passa por aqui: o site lê da Binance.
    """
    return quotes.get(symbols.upper().split(","))
