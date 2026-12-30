"""The person's account: what is stored, a copy of it, and its deletion."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from postgrest.exceptions import APIError

from app.auth.verifier import get_verifier
from app.controllers.deps import AccountServiceDep, CurrentClaimsDep, get_claims
from app.repositories.errors import is_missing_table
from app.schemas.portfolio import AccountOut

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/account",
    tags=["account"],
    dependencies=[Depends(get_claims)],
    responses={503: {"description": "Ainda não disponível, ou exclusão incompleta."}},
)


@router.get("")
def get_account(claims: CurrentClaimsDep, service: AccountServiceDep) -> AccountOut:
    """Quanto há guardado, para a tela de apagar a conta."""
    return service.describe(claims)


@router.get("/export", response_class=JSONResponse)
def export_account(claims: CurrentClaimsDep, service: AccountServiceDep) -> JSONResponse:
    """Tudo o que o app guarda sobre a pessoa, em JSON."""
    return JSONResponse(
        jsonable_encoder(service.export(claims)),
        headers={
            "Content-Disposition": 'attachment; filename="investclaro-meus-dados.json"',
            "Cache-Control": "no-store",
        },
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(claims: CurrentClaimsDep, service: AccountServiceDep) -> Response:
    """Apaga a conta e tudo o que é da pessoa, sem volta.

    Se uma parte falhar, responde 503 e a conta continua: repetir termina a exclusão.
    """
    try:
        service.delete(claims)
    except Exception as error:  # noqa: BLE001 - qualquer falha pede só para repetir
        if isinstance(error, APIError) and is_missing_table(error):
            raise
        logger.error("Exclusão de conta incompleta: %s", type(error).__name__)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não conseguimos apagar tudo. Tente de novo para terminar.",
        ) from None
    get_verifier().forget(claims.sub)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
