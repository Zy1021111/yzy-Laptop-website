from math import ceil

from app.core.exceptions import APIError
from app.repositories.protocols import CatalogRepository
from app.schemas.brand import BrandSummary
from app.schemas.common import ListResponse, Pagination
from app.schemas.laptop import LaptopDetail, LaptopSummary


class CatalogService:
    def __init__(self, repository: CatalogRepository) -> None:
        self.repository = repository

    async def list_laptops(
        self, *, page: int, page_size: int, q: str | None, brand: str | None, category: str | None, sort: str
    ) -> ListResponse[LaptopSummary]:
        items, total = await self.repository.list_laptops(
            page=page, page_size=page_size, q=q, brand=brand, category=category, sort=sort
        )
        return ListResponse(
            items=list(items),
            pagination=Pagination(
                page=page,
                page_size=page_size,
                total=total,
                total_pages=ceil(total / page_size) if total else 0,
            ),
        )

    async def get_laptop(self, slug: str) -> LaptopDetail:
        laptop = await self.repository.get_laptop(slug)
        if laptop is None:
            raise APIError(status_code=404, code="LAPTOP_NOT_FOUND", message="未找到指定笔记本")
        return laptop

    async def list_brands(self) -> ListResponse[BrandSummary]:
        items = await self.repository.list_brands()
        return ListResponse(
            items=list(items),
            pagination=Pagination(
                page=1,
                page_size=len(items) or 1,
                total=len(items),
                total_pages=1,
            ),
        )
