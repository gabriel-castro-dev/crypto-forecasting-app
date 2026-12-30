"""Investment funds: the ones of a portfolio and the search in the CVM registry."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.controllers.deps import FundsServiceDep, get_claims
from app.schemas import funds as schemas

_REFUSED = {409: {"description": "Pedido recusado; `detail` traz o motivo para a pessoa."}}

router = APIRouter(
    prefix="/api/v1/portfolios/{portfolio_id}/funds",
    tags=["funds"],
    dependencies=[Depends(get_claims)],
    responses={
        404: {"description": "Carteira ou lançamento não encontrado."},
        503: {"description": "Fundos ainda não disponíveis."},
    },
)

search_router = APIRouter(
    prefix="/api/v1/funds", tags=["funds"], dependencies=[Depends(get_claims)]
)


@router.get("")
def get_funds(portfolio_id: UUID, service: FundsServiceDep) -> schemas.PortfolioFundsOut:
    """Fundos da carteira: cotas, valor, imposto estimado e rendimento, com o total."""
    return service.overview(str(portfolio_id))


@router.post("/movements", status_code=status.HTTP_201_CREATED, responses=_REFUSED)
def create_movement(
    portfolio_id: UUID, payload: schemas.NewFundMovementIn, service: FundsServiceDep
) -> schemas.FundMovementOut:
    """Lança à mão uma aplicação ou um resgate, por CNPJ ou pelo nome do fundo.

    As cotas vêm da CVM. Até ela publicar a cota do dia, vale o dinheiro aplicado.
    """
    return service.add(str(portfolio_id), payload)


@router.delete("/movements/{movement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movement(portfolio_id: UUID, movement_id: UUID, service: FundsServiceDep) -> Response:
    """Exclui um lançamento feito à mão. Os do extrato saem desfazendo a importação."""
    service.delete(str(portfolio_id), str(movement_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/identify", responses=_REFUSED)
def identify_funds(
    portfolio_id: UUID, payload: list[schemas.FundChoiceIn], service: FundsServiceDep
) -> schemas.FundsIdentifiedOut:
    """Responde, depois da importação, qual fundo da CVM é cada nome do extrato."""
    return schemas.FundsIdentifiedOut(lines=service.identify(str(portfolio_id), payload))


@search_router.get("", responses={503: {"description": "Cadastro ainda não disponível."}})
def search_funds(
    service: FundsServiceDep,
    search: Annotated[str, Query(min_length=3, max_length=160, description="nome ou CNPJ")],
) -> list[schemas.FundOptionOut]:
    """Até cinco fundos abertos com nome parecido, para escolher um."""
    return service.search(search)
