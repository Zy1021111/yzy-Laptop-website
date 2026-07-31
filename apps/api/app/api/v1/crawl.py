from typing import Annotated

from fastapi import APIRouter, Depends, Header

from app.api.v1.dependencies import get_catalog_repository, get_settings
from app.core.config import Settings
from app.core.exceptions import APIError
from app.repositories.postgres import PostgresCatalogRepository
from app.schemas.crawl import (
    CrawlJobRequest,
    CrawlJobResponse,
    CrawlObservation,
    CrawlStatusUpdate,
    CrawlSubmitResponse,
)

router = APIRouter(prefix="/admin/crawl-jobs", tags=["crawl"])
internal_router = APIRouter(prefix="/internal/crawler", tags=["internal"], include_in_schema=False)


@router.post("", response_model=CrawlJobResponse, status_code=202)
async def create_crawl_job(
    request: CrawlJobRequest,
    settings: Settings = Depends(get_settings),
    repository: object = Depends(get_catalog_repository),
    x_api_key: Annotated[str | None, Header()] = None,
) -> CrawlJobResponse:
    if settings.admin_api_key and x_api_key != settings.admin_api_key:
        raise APIError(
            status_code=401, code="INVALID_API_KEY", message="管理接口需要有效的 API Key"
        )
    if not isinstance(repository, PostgresCatalogRepository):
        raise APIError(status_code=503, code="DATABASE_NOT_CONFIGURED", message="数据库尚未配置")
    job_id = await repository.create_crawl_job(
        source_id=request.source_id, job_type=request.job_type, requested_by="admin"
    )
    from celery import Celery

    celery = Celery("laptop_api", broker=settings.redis_url)
    mode = "product" if request.job_type == "single_product" else request.job_type
    celery.send_task(
        "crawler.v1.run_source",
        args=[
            {
                "job_id": job_id,
                "source_id": request.source_id,
                "mode": mode,
                "requested_at": "2026-07-30T00:00:00Z",
                "schema_version": 1,
            }
        ],
        task_id=job_id,
        queue="crawl-default",
    )
    return CrawlJobResponse(job_id=job_id)


@internal_router.post("/products", response_model=CrawlSubmitResponse, status_code=200)
async def ingest_observation(
    observation: CrawlObservation,
    settings: Settings = Depends(get_settings),
    repository: object = Depends(get_catalog_repository),
    x_crawler_token: Annotated[str | None, Header()] = None,
) -> CrawlSubmitResponse:
    if settings.crawler_api_token and x_crawler_token != settings.crawler_api_token:
        raise APIError(
            status_code=401,
            code="INVALID_CRAWLER_TOKEN",
            message="内部接口需要有效的 Crawler Token",
        )
    if not isinstance(repository, PostgresCatalogRepository):
        raise APIError(status_code=503, code="DATABASE_NOT_CONFIGURED", message="数据库尚未配置")
    return await repository.ingest_observation(observation)


@internal_router.post("/jobs/{job_id}/status", status_code=204)
async def update_crawl_status(
    job_id: str,
    update: CrawlStatusUpdate,
    settings: Settings = Depends(get_settings),
    repository: object = Depends(get_catalog_repository),
    x_crawler_token: Annotated[str | None, Header()] = None,
) -> None:
    if settings.crawler_api_token and x_crawler_token != settings.crawler_api_token:
        raise APIError(
            status_code=401,
            code="INVALID_CRAWLER_TOKEN",
            message="内部接口需要有效的 Crawler Token",
        )
    if not isinstance(repository, PostgresCatalogRepository):
        raise APIError(status_code=503, code="DATABASE_NOT_CONFIGURED", message="数据库尚未配置")
    await repository.update_job_status(job_id, update.status, update.error_message)
