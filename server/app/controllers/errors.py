"""Exception handlers shared by every route."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from postgrest.exceptions import APIError

from app.repositories.errors import is_missing_column, is_missing_table
from app.services.portfolio_service import (
    NotFoundError,
    PortfolioError,
    PossibleDuplicateError,
)

logger = logging.getLogger(__name__)

_NOT_READY = "Estes dados ainda não estão disponíveis. Tente novamente mais tarde."


# Recusas escritas nas funções SQL: o código PTxxx carrega o status HTTP, e a mensagem, o motivo.
_REFUSAL_STATUS = {"PT404": status.HTTP_404_NOT_FOUND, "PT409": status.HTTP_409_CONFLICT}
_REFUSALS = {
    "portfolio_not_found": "Carteira não encontrada.",
    "portfolio_limit": "Você chegou ao limite de lançamentos guardados. Apague os que não usa.",
    "fixed_income_exists": "Este papel já está na carteira. Lance a nova aplicação nele.",
    "asset_not_found": "Não encontramos este código.",
    "order_not_found": "Ordem não encontrada.",
    "order_state": "A situação desta ordem mudou. Atualize a página.",
    "order_limit": "Você chegou ao limite de ordens. Cancele as que não usa.",
    "order_validity": "A validade vai de hoje até 90 dias.",
    "idempotency_mismatch": "Esta confirmação já foi usada em outra ordem. Revise e envie de novo.",
    "simulation_started": "O saldo inicial não muda depois da primeira ordem simulada.",
    "simulation_missing": "Escolha o saldo da simulação antes da primeira ordem.",
    "crypto_only_simulated": "Em cripto, por enquanto, só simulação.",
    "whole_units": "Informe uma quantidade inteira.",
    "execution_date": "A data vai do dia em que você preparou a ordem até hoje.",
}
_REFUSED = "Não foi possível concluir. Atualize a página e tente de novo."
# Dado inválido e restrição violada: a mensagem do Postgres pode trazer o valor da pessoa.
_PRIVATE_ERROR_CLASSES = ("22", "23")


def _handle_database_error(request: Request, error: APIError) -> JSONResponse:
    if is_missing_table(error) or is_missing_column(error):
        logger.error("Falta aplicar uma migration no banco: %s", error.message)
        return JSONResponse({"detail": _NOT_READY}, status.HTTP_503_SERVICE_UNAVAILABLE)
    code = error.code or ""
    if code in _REFUSAL_STATUS:
        detail = _REFUSALS.get(error.message, _REFUSED)
        return JSONResponse({"detail": detail}, _REFUSAL_STATUS[code])
    # Sem traceback de propósito: ele imprimiria o campo "details", com a linha recusada.
    message = "(omitida)" if code.startswith(_PRIVATE_ERROR_CLASSES) else error.message
    logger.error("Erro %s do banco em %s: %s", code, request.scope["route"].path, message)
    return JSONResponse({"detail": "Internal Server Error"}, status.HTTP_500_INTERNAL_SERVER_ERROR)


def _handle_portfolio_error(_request: Request, error: PortfolioError) -> JSONResponse:
    not_found = isinstance(error, NotFoundError)
    status_code = status.HTTP_404_NOT_FOUND if not_found else status.HTTP_409_CONFLICT
    body = {"detail": str(error)}
    if isinstance(error, PossibleDuplicateError):
        body |= {"code": "possible_duplicate", "trade_date": error.trade_date.isoformat()}
    return JSONResponse(body, status_code)


def register_error_handlers(application: FastAPI) -> None:
    """Answer 503 on any route that reads a table or column the database does not have yet.

    The code is deployed before migrations are applied by hand, so a missing table is
    an expected, temporary state. Other database errors remain a 500, logged without
    the values that caused them.
    """
    application.add_exception_handler(APIError, _handle_database_error)
    application.add_exception_handler(PortfolioError, _handle_portfolio_error)
