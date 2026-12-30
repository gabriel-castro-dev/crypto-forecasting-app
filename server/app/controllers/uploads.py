"""Reading of uploaded files without letting them touch the disk."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from pydantic import TypeAdapter, ValidationError
from starlette.datastructures import FormData, UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.controllers.deps import CurrentClaimsDep
from app.schemas.funds import FundChoiceIn
from app.schemas.portfolio import ResolutionIn
from app.services.portfolio_import_service import UploadedFile

MAX_FILES = 10
MAX_BODY_BYTES = 15 * 1024 * 1024
_MAX_RESOLUTIONS_BYTES = 64 * 1024
_WHAT_TO_SEND = "Envie o Excel (.xlsx) baixado da B3 ou o extrato de fundos (.pdf) do Inter."

_resolutions = TypeAdapter(list[ResolutionIn])
_fund_choices = TypeAdapter(list[FundChoiceIn])

# O corpo é lido à mão, então o OpenAPI precisa ser descrito aqui.
IMPORT_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["files"],
                    "properties": {
                        "files": {
                            "type": "array",
                            "items": {"type": "string", "format": "binary"},
                            "maxItems": MAX_FILES,
                            "description": "Relatórios .xlsx da B3, até 5 MB cada, e extratos de "
                            "fundos do Inter em .pdf, até 2 MB cada; 15 MB no total",
                        },
                        "resolutions": {
                            "type": "string",
                            "description": "JSON com a lista de ResolutionIn, opcional",
                        },
                        "fund_choices": {
                            "type": "string",
                            "description": "JSON com a lista de FundChoiceIn, opcional",
                        },
                    },
                }
            }
        },
    }
}


class _InMemoryParser(MultiPartParser):
    """The default parser writes files above 1 MB to the disk."""

    spool_max_size = MAX_BODY_BYTES + 1


class ImportForm:
    def __init__(
        self,
        files: list[UploadedFile],
        resolutions: list[ResolutionIn],
        fund_choices: list[FundChoiceIn],
    ):
        self.files = files
        self.resolutions = resolutions
        self.fund_choices = fund_choices


async def read_import_form(request: Request, _claims: CurrentClaimsDep) -> ImportForm:
    """Files and answers of an import.

    FastAPI would read the body before checking the token. Here the token comes first, so
    only a signed-in person can make the server hold a file.
    """
    if not request.headers.get("content-type", "").startswith("multipart/form-data"):
        raise _refuse(_WHAT_TO_SEND)
    parser = _InMemoryParser(
        request.headers,
        _limited(request),
        max_files=MAX_FILES,
        max_fields=2,
        max_part_size=_MAX_RESOLUTIONS_BYTES,
    )
    try:
        form = await parser.parse()
    except MultiPartException:
        raise _refuse(f"Envie até {MAX_FILES} arquivos por vez.") from None
    async with _closing(form):
        files = [
            UploadedFile(name=(item.filename or "arquivo")[:120], content=await item.read())
            for item in form.getlist("files")
            if isinstance(item, UploadFile)
        ]
        answers = form.get("resolutions") or "[]"
        choices = form.get("fund_choices") or "[]"
    if not files:
        raise _refuse(_WHAT_TO_SEND)
    try:
        return ImportForm(
            files, _resolutions.validate_json(answers), _fund_choices.validate_json(choices)
        )
    except ValidationError:
        raise _refuse("As respostas sobre códigos ou fundos são inválidas.") from None


class _closing:
    def __init__(self, form: FormData):
        self._form = form

    async def __aenter__(self) -> FormData:
        return self._form

    async def __aexit__(self, *_exc_info) -> None:
        await self._form.close()


async def _limited(request: Request) -> AsyncGenerator[bytes, None]:
    """Body counted while it arrives: the size informed by the client is not trusted."""
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received > MAX_BODY_BYTES:
            raise HTTPException(
                status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Os arquivos passam de 15 MB. Envie menos por vez.",
            )
        yield chunk


def _refuse(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, detail=detail)


ImportFormDep = Annotated[ImportForm, Depends(read_import_form)]
