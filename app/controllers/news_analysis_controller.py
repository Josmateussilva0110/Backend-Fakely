from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response, status

from app.core.config import get_settings
from app.core.dependencies import get_news_analysis_service
from app.core.security import limiter, require_admin_key
from app.models.news_analysis_model import PUBLIC_ID_MAX_LENGTH
from app.schemas.common import ErrorResponse, Page, build_page
from app.schemas.news_analysis.create import NewsAnalysisCreate
from app.schemas.news_analysis.filters import NewsAnalysisFilters
from app.schemas.news_analysis.response import NewsAnalysisResponse, NewsAnalysisSummaryResponse
from app.services.news_analysis_service import NewsAnalysisService

# Só caracteres de secrets.token_urlsafe; qualquer outra coisa nem chega ao banco
PublicId = Annotated[str, Path(min_length=1, max_length=PUBLIC_ID_MAX_LENGTH, pattern=r"^[A-Za-z0-9_-]+$")]

router = APIRouter(
    prefix="/news-analyses",
    tags=["news-analyses"],
    responses={422: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
)


@router.post("", response_model=NewsAnalysisResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(lambda: get_settings().rate_limit_create)
def create_news_analysis(
    request: Request,
    response: Response,
    data: NewsAnalysisCreate,
    service: NewsAnalysisService = Depends(get_news_analysis_service),
):
    analysis = service.create(data)
    response.headers["Location"] = str(request.url_for("get_news_analysis", public_id=analysis.public_id))
    return analysis


# Todas as análises (textos enviados por outras pessoas): só para administração
@router.get(
    "",
    response_model=Page[NewsAnalysisSummaryResponse],
    dependencies=[Depends(require_admin_key)],
    responses={403: {"model": ErrorResponse}},
)
def list_news_analyses(
    filters: Annotated[NewsAnalysisFilters, Query()],
    service: NewsAnalysisService = Depends(get_news_analysis_service),
):
    return build_page(NewsAnalysisSummaryResponse, *service.list(filters), filters)


# Quem tem o link (identificador público aleatório) lê a análise; o id sequencial não serve aqui
@router.get("/{public_id}", response_model=NewsAnalysisResponse, responses={404: {"model": ErrorResponse}})
def get_news_analysis(public_id: PublicId, service: NewsAnalysisService = Depends(get_news_analysis_service)):
    return service.get_by_public_id(public_id)
