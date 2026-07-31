from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query

from app.api.v1.dependencies import get_catalog_repository
from app.repositories.protocols import CatalogRepository
from app.schemas.common import ListResponse
from app.schemas.laptop import LaptopDetail, LaptopSummary
from app.services.catalog_service import CatalogService

router = APIRouter(prefix="/laptops", tags=["laptops"])
Sort = Literal["relevance", "latest", "price_asc", "price_desc", "name_asc", "name_desc"]


@router.get("", response_model=ListResponse[LaptopSummary])
async def list_laptops(
    repository: Annotated[CatalogRepository, Depends(get_catalog_repository)],
    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    brand: Annotated[str | None, Query(min_length=1, max_length=80)] = None,
    category: Annotated[str | None, Query(min_length=1, max_length=80)] = None,
    sort: Sort = "latest",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 24,
) -> ListResponse[LaptopSummary]:
    return await CatalogService(repository).list_laptops(
        page=page, page_size=page_size, q=q, brand=brand, category=category, sort=sort
    )


@router.get("/{slug}", response_model=LaptopDetail)
async def get_laptop(
    slug: Annotated[str, Path(min_length=1, max_length=150)],
    repository: Annotated[CatalogRepository, Depends(get_catalog_repository)],
) -> LaptopDetail:
    return await CatalogService(repository).get_laptop(slug)
