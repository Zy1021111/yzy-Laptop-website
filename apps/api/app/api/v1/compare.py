from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.dependencies import get_catalog_repository
from app.repositories.compare import CompareRepository
from app.schemas.compare import CompareResponse
from app.services.compare_service import CompareService

router = APIRouter(prefix="/compare", tags=["compare"])


@router.get("", response_model=CompareResponse)
async def compare_variants(
    variant_ids: Annotated[list[UUID], Query(alias="variant_id")],
    repository: Annotated[CompareRepository, Depends(get_catalog_repository)],
) -> CompareResponse:
    return await CompareService(repository).compare(variant_ids)
