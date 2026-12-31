"""Portfolios of the signed-in person: screens, entries and imports."""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from postgrest.exceptions import APIError

from app.controllers.deps import (
    FixedIncomeServiceDep,
    NewsServiceDep,
    PortfolioImportServiceDep,
    PortfolioRepoDep,
    PortfolioServiceDep,
    WealthServiceDep,
    get_claims,
)
from app.controllers.news import NewsCursor, NewsLimit
from app.controllers.uploads import IMPORT_BODY, ImportFormDep
from app.news.sources import topic_rules
from app.repositories.errors import UNIQUE_VIOLATION, is_missing_table
from app.schemas import portfolio as schemas
from app.schemas.news import LabelEffectsOut, NewsHighlightsOut, NewsPageOut
from app.schemas.wealth import WealthOut, WealthPerformanceOut, WealthRiskOut
from app.services.news_effects import effects_on
from app.services.news_service import read_cursor
from app.services.portfolio_service import NotFoundError, PortfolioError

router = APIRouter(
    prefix="/api/v1/portfolios",
    tags=["portfolios"],
    dependencies=[Depends(get_claims)],
    responses={
        404: {"description": "Carteira, ativo ou lançamento não encontrado."},
        503: {"description": "Carteira ainda não disponível."},
    },
)

_REFUSED = {409: {"description": "Pedido recusado; `detail` traz o motivo para a pessoa."}}
_Symbol = Annotated[str, Path(pattern=r"^[A-Za-z0-9]{1,20}$", description="ex.: PETR4")]


@router.get("")
def list_portfolios(repo: PortfolioRepoDep) -> list[schemas.PortfolioOut]:
    """Carteiras reais, da mais antiga para a mais nova. Lista vazia: ainda não tem.

    As simuladas ficam em `/simulations`, para nunca entrarem na soma do que é real.
    """
    rows = repo.list_portfolios()
    return [schemas.PortfolioOut.model_validate(row) for row in rows if row["kind"] == "real"]


@router.post("", status_code=status.HTTP_201_CREATED, responses=_REFUSED)
def create_portfolio(payload: schemas.PortfolioIn, repo: PortfolioRepoDep) -> schemas.PortfolioOut:
    """Cria a carteira. Repetir com o mesmo nome e tipo devolve a que já existe."""
    return schemas.PortfolioOut.model_validate(repo.get_or_create(payload.name, payload.kind))


@router.patch("/{portfolio_id}", responses=_REFUSED)
def rename_portfolio(
    portfolio_id: UUID, payload: schemas.PortfolioRenameIn, repo: PortfolioRepoDep
) -> schemas.PortfolioOut:
    """Muda o nome da carteira. Só o nome: nada do que está dentro dela é tocado."""
    try:
        row = repo.rename(str(portfolio_id), payload.name)
    except APIError as error:
        if error.code != UNIQUE_VIOLATION:
            raise
        raise PortfolioError("Você já tem uma carteira com este nome.") from error
    if row is None:
        raise NotFoundError("Carteira não encontrada.")
    return schemas.PortfolioOut.model_validate(row)


@router.get("/{portfolio_id}/summary")
def get_summary(portfolio_id: UUID, service: PortfolioServiceDep) -> schemas.SummaryOut:
    """Valor, posições, resultado do ano e o que precisa da pessoa."""
    return service.summary(str(portfolio_id))


@router.get(
    "/{portfolio_id}/wealth",
    responses={409: {"description": "Carteira simulada: não é patrimônio."}},
)
def get_wealth(
    portfolio_id: UUID,
    service: WealthServiceDep,
    months: Annotated[int, Query(ge=1, le=60, description="inclui o mês atual")] = 12,
) -> WealthOut:
    """Tudo o que a pessoa tem: total por classe, evolução mês a mês e faixa provável.

    A projeção é uma faixa, nunca promessa, e diz quanto da carteira ela cobre.
    """
    return service.wealth(str(portfolio_id), months)


@router.get(
    "/{portfolio_id}/wealth/performance",
    responses={409: {"description": "Carteira simulada: não é patrimônio."}},
)
def get_wealth_performance(
    portfolio_id: UUID, service: WealthServiceDep, period: schemas.Period = "ytd"
) -> WealthPerformanceOut:
    """Quanto tudo rendeu no período, em reais, ao lado do CDI e do Ibovespa.

    A comparação aplica o mesmo dinheiro, nos mesmos dias. Tudo antes do imposto de renda.
    """
    return service.performance(str(portfolio_id), period)


@router.get(
    "/{portfolio_id}/wealth/risk",
    responses={409: {"description": "Carteira simulada: não é patrimônio."}},
)
def get_wealth_risk(portfolio_id: UUID, service: WealthServiceDep) -> WealthRiskOut:
    """De quem o dinheiro depende, o que o FGC garante, quando ele pode voltar e quanto cai
    com a bolsa. Nunca diz o que fazer com ele."""
    return service.risk(str(portfolio_id))


@router.get("/{portfolio_id}/performance")
def get_performance(
    portfolio_id: UUID, service: PortfolioServiceDep, period: schemas.Period = "ytd"
) -> schemas.PerformanceOut:
    """Rentabilidade ponderada pelo tempo, com CDI e Ibovespa desde a mesma data."""
    return service.performance(str(portfolio_id), period)


@router.get("/{portfolio_id}/income")
def get_income(portfolio_id: UUID, service: PortfolioServiceDep) -> schemas.PortfolioIncomeOut:
    """Proventos a receber e recebidos, conforme a quantidade na data-com."""
    return service.income(str(portfolio_id))


@router.get("/{portfolio_id}/risk")
def get_risk(portfolio_id: UUID, service: PortfolioServiceDep) -> schemas.RiskOut:
    """Raio-X: concentração, oscilação, maior queda e sensibilidade ao Ibovespa."""
    return service.risk(str(portfolio_id))


@router.get(
    "/{portfolio_id}/sales-tax",
    responses={409: {"description": "Carteira simulada: não há imposto."}},
)
def get_sales_tax(
    portfolio_id: UUID,
    service: PortfolioServiceDep,
    year: Annotated[
        Optional[int], Query(ge=1990, le=2100, description="padrão: o ano atual")
    ] = None,
) -> schemas.SalesTaxOut:
    """Vendas de cada mês contra o limite, resultado e prejuízo a compensar.

    Mostra a regra geral com os números da pessoa. Nunca o valor a pagar.
    """
    return service.sales_tax(str(portfolio_id), year)


@router.get("/{portfolio_id}/signals")
def list_portfolio_signals(
    portfolio_id: UUID, service: PortfolioServiceDep
) -> list[schemas.PortfolioSignalOut]:
    """Sinais dos ativos que a pessoa tem, os novos primeiro. Nunca diz o que fazer."""
    return service.signals(str(portfolio_id))


@router.get("/{portfolio_id}/news-highlights")
def get_news_highlights(
    portfolio_id: UUID, service: PortfolioServiceDep, news: NewsServiceDep
) -> NewsHighlightsOut:
    """Variações fortes do último pregão e fatos relevantes dos ativos que a pessoa tem.

    Nunca traz manchete de jornal.
    """
    return news.highlights(service.held_assets(str(portfolio_id)))


@router.get("/{portfolio_id}/news")
def list_portfolio_news(
    portfolio_id: UUID,
    service: PortfolioServiceDep,
    news: NewsServiceDep,
    limit: NewsLimit = 10,
    before: NewsCursor = None,
) -> NewsPageOut:
    """Notícias e documentos oficiais que citam o que a pessoa tem na bolsa hoje."""
    held = service.held_assets(str(portfolio_id))
    return news.for_assets(held, limit, read_cursor(before) if before else None)


@router.get("/{portfolio_id}/news-labels")
def list_news_labels(
    portfolio_id: UUID, service: PortfolioServiceDep, fixed_income: FixedIncomeServiceDep
) -> LabelEffectsOut:
    """O que a pessoa tem que costuma sentir cada rótulo de notícia: "Pode mexer com PETR4".

    Vem de uma tabela fixa, nunca da manchete. Basta pedir uma vez por visita.
    """
    held = service.held_assets(str(portfolio_id))
    try:
        papers, has_fixed_income = fixed_income.overview(str(portfolio_id)).papers, True
    except APIError as error:
        if not is_missing_table(error):
            raise
        papers, has_fixed_income = [], False
    return LabelEffectsOut(
        effects=effects_on(topic_rules().labels.values(), held, papers),
        has_fixed_income=has_fixed_income,
    )


@router.get("/{portfolio_id}/transactions")
def list_transactions(
    portfolio_id: UUID,
    service: PortfolioServiceDep,
    symbol: Annotated[Optional[str], Query(pattern=r"^[A-Za-z0-9]{1,20}$")] = None,
) -> list[schemas.TransactionOut]:
    """Lançamentos, do mais recente para o mais antigo."""
    return service.transactions(str(portfolio_id), symbol and symbol.upper())


@router.post(
    "/{portfolio_id}/transactions", status_code=status.HTTP_201_CREATED, responses=_REFUSED
)
def create_transaction(
    portfolio_id: UUID, payload: schemas.NewTransactionIn, service: PortfolioServiceDep
) -> schemas.TransactionOut:
    """Lança compra, venda, posição que a pessoa já tem ou evento da empresa.

    Repetir o envio com a mesma `idempotency_key` devolve o lançamento já gravado.
    """
    return service.add(str(portfolio_id), payload)


@router.put("/{portfolio_id}/transactions/{transaction_id}", responses=_REFUSED)
def update_transaction(
    portfolio_id: UUID,
    transaction_id: UUID,
    payload: schemas.TransactionIn,
    service: PortfolioServiceDep,
) -> schemas.TransactionOut:
    """Corrige um lançamento, inclusive importado. O mesmo arquivo não o traz de volta."""
    return service.update(str(portfolio_id), str(transaction_id), payload)


@router.delete(
    "/{portfolio_id}/transactions/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_transaction(
    portfolio_id: UUID, transaction_id: UUID, service: PortfolioServiceDep
) -> Response:
    """Exclui um lançamento. Se veio de arquivo, importar de novo o traz de volta."""
    service.delete(str(portfolio_id), str(transaction_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{portfolio_id}/imports/preview",
    openapi_extra=IMPORT_BODY,
    responses={400: {"description": "Envio inválido."}, 413: {"description": "Mais de 15 MB."}},
)
def preview_import(
    portfolio_id: UUID, form: ImportFormDep, service: PortfolioImportServiceDep
) -> schemas.ImportPreviewOut:
    """Mostra o que entraria, sem gravar. Cada arquivo recusado traz o motivo em `error`."""
    return service.preview(str(portfolio_id), form.files, form.resolutions, form.fund_choices)


@router.post(
    "/{portfolio_id}/imports",
    status_code=status.HTTP_201_CREATED,
    openapi_extra=IMPORT_BODY,
    responses={
        400: {"description": "Envio inválido."},
        413: {"description": "Mais de 15 MB."},
        **_REFUSED,
    },
)
def create_import(
    portfolio_id: UUID, form: ImportFormDep, service: PortfolioImportServiceDep
) -> schemas.ImportResultOut:
    """Importa os mesmos arquivos da prévia, com as respostas em `resolutions` e
    `fund_choices`."""
    return service.run(str(portfolio_id), form.files, form.resolutions, form.fund_choices)


@router.get("/{portfolio_id}/imports")
def list_imports(portfolio_id: UUID, repo: PortfolioRepoDep) -> list[schemas.ImportBatchOut]:
    """Importações feitas, da mais recente para a mais antiga."""
    return [schemas.ImportBatchOut.model_validate(row) for row in repo.imports(str(portfolio_id))]


@router.delete("/{portfolio_id}/imports/{batch_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_import(portfolio_id: UUID, batch_id: UUID, repo: PortfolioRepoDep) -> Response:
    """Desfaz uma importação: saem os lançamentos que ela criou."""
    if not repo.delete_import(str(portfolio_id), str(batch_id)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Importação não encontrada.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{portfolio_id}/resolutions")
def resolve_symbols(
    portfolio_id: UUID, payload: list[schemas.ResolutionIn], service: PortfolioServiceDep
) -> schemas.ResolvedOut:
    """Responde, depois da importação, qual é o ativo de um código não reconhecido."""
    return schemas.ResolvedOut(transactions=service.resolve(str(portfolio_id), payload))


@router.get("/{portfolio_id}/differences")
def list_differences(
    portfolio_id: UUID, service: PortfolioServiceDep
) -> list[schemas.DifferenceOut]:
    """Ativos em que a quantidade calculada não bate com a última Posição importada."""
    return service.differences(str(portfolio_id))


@router.post("/{portfolio_id}/differences/{symbol}/adjust", status_code=status.HTTP_201_CREATED)
def adjust_difference(
    portfolio_id: UUID, symbol: _Symbol, service: PortfolioServiceDep
) -> schemas.TransactionOut:
    """Aceita a quantidade da B3, com um lançamento de ajuste pelo preço médio atual."""
    return service.adjust(str(portfolio_id), symbol.upper())
