"""Exception handlers shared by every route."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from postgrest.exceptions import APIError

from app.repositories.errors import is_missing_table
from app.services.portfolio_service import NotFoundError, PortfolioError

logger = logging.getLogger(__name__)

_NOT_READY = "Estes dados ainda não estão disponíveis. Tente novamente mais tarde."


# Recusas escritas nas funções SQL da carteira: o código PTxxx carrega o status HTTP.
_REFUSALS = {
    "PT404": (status.HTTP_404_NOT_FOUND, "Carteira não encontrada."),
    "PT409": (
        status.HTTP_409_CONFLICT,
        "Você chegou ao limite de lançamentos guardados. Apague os que não usa.",
    ),
}
# Dado inválido e restrição violada: a mensagem do Postgres pode trazer o valor da pessoa.
_PRIVATE_ERROR_CLASSES = ("22", "23")


def _handle_database_error(request: Request, error: APIError) -> JSONResponse:
    if is_missing_table(error):
        logger.error("Falta aplicar uma migration no banco: %s", error.message)
        return JSONResponse({"detail": _NOT_READY}, status.HTTP_503_SERVICE_UNAVAILABLE)
    code = error.code or ""
    if code in _REFUSALS:
        status_code, detail = _REFUSALS[code]
        return JSONResponse({"detail": detail}, status_code)
    # Sem traceback de propósito: ele imprimiria o campo "details", com a linha recusada.
    message = "(omitida)" if code.startswith(_PRIVATE_ERROR_CLASSES) else error.message
    logger.error("Erro %s do banco em %s: %s", code, request.scope["route"].path, message)
    return JSONResponse({"detail": "Internal Server Error"}, status.HTTP_500_INTERNAL_SERVER_ERROR)


def _handle_portfolio_error(_request: Request, error: PortfolioError) -> JSONResponse:
    not_found = isinstance(error, NotFoundError)
    status_code = status.HTTP_404_NOT_FOUND if not_found else status.HTTP_409_CONFLICT
    return JSONResponse({"detail": str(error)}, status_code)


def register_error_handlers(application: FastAPI) -> None:
    """Answer 503 on any route that reads a table the database does not have yet.

    The code is deployed before migrations are applied by hand, so a missing table is
    an expected, temporary state. Other database errors remain a 500, logged without
    the values that caused them.
    """
    application.add_exception_handler(APIError, _handle_database_error)
    application.add_exception_handler(PortfolioError, _handle_portfolio_error)
