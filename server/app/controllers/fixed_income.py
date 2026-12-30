"""Fixed income of a portfolio: CDB, LCI, LCA, LIG, Tesouro and other papers off the exchange."""

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from app.controllers.deps import FixedIncomeServiceDep, get_claims
from app.schemas import fixed_income as schemas

router = APIRouter(
    prefix="/api/v1/portfolios/{portfolio_id}/fixed-income",
    tags=["fixed-income"],
    dependencies=[Depends(get_claims)],
    responses={
        404: {"description": "Carteira, papel ou movimento não encontrado."},
        503: {"description": "Renda fixa ainda não disponível."},
    },
)

_REFUSED = {409: {"description": "Pedido recusado; `detail` traz o motivo para a pessoa."}}


@router.get("")
def get_fixed_income(portfolio_id: UUID, service: FixedIncomeServiceDep) -> schemas.FixedIncomeOut:
    """Papéis ainda não resgatados, com valor, origem do valor e imposto estimado."""
    return service.overview(str(portfolio_id))


@router.post("", status_code=status.HTTP_201_CREATED, responses=_REFUSED)
def create_paper(
    portfolio_id: UUID, payload: schemas.NewPaperIn, service: FixedIncomeServiceDep
) -> schemas.PaperOut:
    """Lança um papel à mão, com a primeira aplicação."""
    return service.add(str(portfolio_id), payload)


@router.get("/movements")
def list_movements(
    portfolio_id: UUID, service: FixedIncomeServiceDep
) -> list[schemas.PaperMovementOut]:
    """Aplicações, resgates e juros, do mais recente para o mais antigo."""
    return service.movements(str(portfolio_id))


@router.put("/movements/{movement_id}", responses=_REFUSED)
def update_movement(
    portfolio_id: UUID,
    movement_id: UUID,
    payload: schemas.PaperMovementIn,
    service: FixedIncomeServiceDep,
) -> schemas.PaperMovementOut:
    """Corrige um movimento, inclusive importado. O mesmo arquivo não o traz de volta."""
    return service.update_movement(str(portfolio_id), str(movement_id), payload)


@router.delete("/movements/{movement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movement(
    portfolio_id: UUID, movement_id: UUID, service: FixedIncomeServiceDep
) -> Response:
    """Exclui um movimento. O último movimento leva o papel junto.

    Se veio de arquivo, importar de novo o traz de volta.
    """
    service.delete_movement(str(portfolio_id), str(movement_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{paper_id}", responses=_REFUSED)
def update_paper(
    portfolio_id: UUID,
    paper_id: UUID,
    payload: schemas.PaperTermsIn,
    service: FixedIncomeServiceDep,
) -> schemas.PaperOut:
    """Informa ou corrige taxa, vencimento e emissor. Substitui todos os campos enviados."""
    return service.update(str(portfolio_id), str(paper_id), payload)


@router.delete("/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_paper(portfolio_id: UUID, paper_id: UUID, service: FixedIncomeServiceDep) -> Response:
    """Exclui o papel e todos os movimentos dele."""
    service.delete(str(portfolio_id), str(paper_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{paper_id}/movements", status_code=status.HTTP_201_CREATED, responses=_REFUSED)
def create_movement(
    portfolio_id: UUID,
    paper_id: UUID,
    payload: schemas.NewPaperMovementIn,
    service: FixedIncomeServiceDep,
) -> schemas.PaperMovementOut:
    """Lança outra aplicação, um resgate ou juros recebidos."""
    return service.add_movement(str(portfolio_id), str(paper_id), payload)
