"""Orders of the signed-in person. Nothing here is sent to a broker."""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.controllers.deps import OrdersServiceDep, SimulatedAccountsDep, get_claims
from app.market_data.models import Market
from app.orders.models import ExecutorName, OrderState
from app.schemas import orders as schemas

_NOT_READY = {503: {"description": "Ordens ainda não disponíveis."}}
_REFUSED = {409: {"description": "Pedido recusado; `detail` traz o motivo para a pessoa."}}

router = APIRouter(
    prefix="/api/v1/orders",
    tags=["orders"],
    dependencies=[Depends(get_claims)],
    responses={404: {"description": "Ordem ou ativo não encontrado."}, **_NOT_READY},
)
simulations_router = APIRouter(
    prefix="/api/v1/simulations",
    tags=["orders"],
    dependencies=[Depends(get_claims)],
    responses=_NOT_READY,
)


@router.post("/preview", responses=_REFUSED)
def preview_order(
    payload: schemas.OrderPreviewIn, service: OrdersServiceDep
) -> schemas.OrderPreviewOut:
    """Resumo para a tela de confirmação, sem gravar. `refusal` diz por que não dá para seguir."""
    return service.preview(payload)


@router.post("", status_code=status.HTTP_201_CREATED, responses=_REFUSED)
def create_order(payload: schemas.OrderIn, service: OrdersServiceDep) -> schemas.OrderDetailOut:
    """Guarda a ordem confirmada. Repetir com a mesma `idempotency_key` devolve a mesma ordem."""
    return service.place(payload)


@router.get("")
def list_orders(
    service: OrdersServiceDep,
    state: Annotated[Optional[list[OrderState]], Query()] = None,
    executor: Optional[ExecutorName] = None,
) -> list[schemas.OrderOut]:
    """Ordens, da mais recente para a mais antiga. `state` pode ser repetido."""
    return service.list_orders(state, executor)


@router.get("/{order_id}")
def get_order(order_id: UUID, service: OrdersServiceDep) -> schemas.OrderDetailOut:
    """Uma ordem, com o histórico."""
    return service.get(str(order_id))


@router.post("/{order_id}/cancel", responses=_REFUSED)
def cancel_order(order_id: UUID, service: OrdersServiceDep) -> schemas.OrderDetailOut:
    """Cancela. Simulada que já passou por uma abertura fica com `cancel_requested`."""
    return service.cancel(str(order_id))


@router.post(
    "/{order_id}/executed",
    responses=_REFUSED | {409: {"model": schemas.ExecutionRefusedOut, **_REFUSED[409]}},
)
def mark_order_executed(
    order_id: UUID, payload: schemas.OrderExecutedIn, service: OrdersServiceDep
) -> schemas.OrderDetailOut:
    """A pessoa executou na corretora: cria o lançamento na carteira real. Vale para vencida.

    409 com `code` = `possible_duplicate`: a B3 já trouxe um negócio igual em outra data.
    """
    return service.mark_executed(str(order_id), payload)


@router.post("/{order_id}/not_executed", responses=_REFUSED)
def mark_order_not_executed(order_id: UUID, service: OrdersServiceDep) -> schemas.OrderDetailOut:
    """Encerra a pergunta: cancela a ordem pronta ou registra a resposta na vencida."""
    return service.mark_not_executed(str(order_id))


@simulations_router.get("")
def list_simulations(accounts: SimulatedAccountsDep) -> list[schemas.SimulationOut]:
    """Dinheiro fictício em cada mercado. Antes da primeira ordem, mostra os valores padrão."""
    return accounts.describe_all()


@simulations_router.put("/{market}", responses=_REFUSED)
def configure_simulation(
    market: Market, payload: schemas.SimulationIn, accounts: SimulatedAccountsDep
) -> schemas.SimulationOut:
    """Escolhe o saldo inicial, até a primeira ordem, e o custo das ordens, quando quiser."""
    return accounts.configure(market, payload)
