"""Read endpoint for benchmark series."""

from datetime import date
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query

from app.controllers.deps import BenchmarksRepoDep, get_claims
from app.market_data.models import Benchmark
from app.schemas.assets import BenchmarkValueOut

router = APIRouter(
    prefix="/api/v1/benchmarks",
    tags=["benchmarks"],
    dependencies=[Depends(get_claims)],
)


@router.get("/{code}")
def list_benchmark_values(
    code: Benchmark,
    repo: BenchmarksRepoDep,
    limit: Annotated[int, Query(ge=1, le=1000)] = 252,
    start: Annotated[Optional[date], Query(description="AAAA-MM-DD, inclusivo")] = None,
    end: Annotated[Optional[date], Query(description="AAAA-MM-DD, inclusivo")] = None,
) -> list[BenchmarkValueOut]:
    """CDI (% ao dia) ou Ibovespa (pontos), do mais recente para o mais antigo."""
    return [BenchmarkValueOut.model_validate(row) for row in repo.query(code, limit, start, end)]
