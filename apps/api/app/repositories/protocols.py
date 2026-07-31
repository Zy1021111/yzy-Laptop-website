from collections.abc import Sequence
from typing import Protocol

from app.repositories.compare import CompareRepository
from app.schemas.brand import BrandSummary
from app.schemas.laptop import LaptopDetail, LaptopSummary


class CatalogRepository(CompareRepository, Protocol):
    async def list_laptops(
        self, *, page: int, page_size: int, q: str | None, brand: str | None, category: str | None, sort: str
    ) -> tuple[Sequence[LaptopSummary], int]: ...

    async def get_laptop(self, slug: str) -> LaptopDetail | None: ...

    async def list_brands(self) -> Sequence[BrandSummary]: ...
