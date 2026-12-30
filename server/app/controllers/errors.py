"""Exception handlers shared by every route."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from postgrest.exceptions import APIError

from app.repositories.errors import is_missing_table

logger = logging.getLogger(__name__)

_NOT_READY = "Estes dados ainda não estão disponíveis. Tente novamente mais tarde."


def _handle_database_error(_request: Request, error: APIError) -> JSONResponse:
    if not is_missing_table(error):
        raise error
    logger.error("Falta aplicar uma migration no banco: %s", error.message)
    return JSONResponse({"detail": _NOT_READY}, status.HTTP_503_SERVICE_UNAVAILABLE)


def register_error_handlers(application: FastAPI) -> None:
    """Answer 503 on any route that reads a table the database does not have yet.

    The code is deployed before migrations are applied by hand, so a missing table is
    an expected, temporary state. Other database errors remain a 500.
    """
    application.add_exception_handler(APIError, _handle_database_error)
