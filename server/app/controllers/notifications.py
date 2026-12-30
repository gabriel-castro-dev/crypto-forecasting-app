"""Notices of the bell of the signed-in person."""

from fastapi import APIRouter, Depends, status

from app.controllers.deps import NotificationsServiceDep, get_claims
from app.schemas.notifications import NotificationsOut, ReadNoticesIn

router = APIRouter(
    prefix="/api/v1/notifications",
    tags=["notifications"],
    dependencies=[Depends(get_claims)],
    responses={503: {"description": "Avisos ainda não disponíveis."}},
)


@router.get("")
def list_notifications(service: NotificationsServiceDep) -> NotificationsOut:
    """O que importa agora nas carteiras reais, por importância e data.

    Aviso que não pede resposta tem limite por dia. Mudança de regra não vem aqui: os textos
    aprovados estão no site, e a API só guarda quais já foram lidos.
    """
    return service.current()


@router.post("/read", status_code=status.HTTP_204_NO_CONTENT)
def mark_notifications_read(payload: ReadNoticesIn, service: NotificationsServiceDep) -> None:
    """Marca como lidos. Repetir não muda nada."""
    service.mark_read(payload.keys)
