from collections.abc import Sequence
from uuid import UUID

from app.core.exceptions import APIError
from app.repositories.compare import CompareRepository
from app.schemas.compare import CompareResponse


class CompareService:
    def __init__(self, repository: CompareRepository) -> None:
        self.repository = repository

    async def compare(self, variant_ids: Sequence[UUID]) -> CompareResponse:
        unique_ids = list(dict.fromkeys(variant_ids))
        if len(unique_ids) < 2:
            raise APIError(
                status_code=400,
                code="COMPARE_MIN_VARIANTS",
                message="至少选择 2 款配置进行比较",
            )
        if len(unique_ids) > 4:
            raise APIError(
                status_code=400,
                code="COMPARE_MAX_VARIANTS",
                message="最多比较 4 款配置",
            )
        items, invalid_ids = await self.repository.compare_variants(unique_ids)
        return CompareResponse(items=items, invalid_variant_ids=invalid_ids)
