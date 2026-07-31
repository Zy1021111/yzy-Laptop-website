from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.v1.dependencies import get_catalog_repository
from app.repositories.protocols import CatalogRepository
from app.schemas.brand import BrandSummary
from app.schemas.common import ListResponse
from app.services.catalog_service import CatalogService

router = APIRouter(prefix="/brands", tags=["brands"])


@router.get("", response_model=ListResponse[BrandSummary])
async def list_brands(
    repository: Annotated[CatalogRepository, Depends(get_catalog_repository)],
) -> ListResponse[BrandSummary]:
    return await CatalogService(repository).list_brands()
