from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CompareProduct(BaseModel):
    slug: str
    name: str
    brand: str
    primary_image_url: str | None = None


class CompareOffer(BaseModel):
    source_name: str
    source_type: str
    price: Decimal | None = None
    availability: str
    url: str | None = None
    captured_at: datetime | None = None
    is_stale: bool = False


class ComparePriceSummary(BaseModel):
    current_lowest_price: Decimal | None = None
    lowest_price_30d: Decimal | None = None


class CompareItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    variant_id: UUID
    product: CompareProduct
    variant_name: str
    updated_at: datetime
    specs: dict[str, Any]
    offers: list[CompareOffer]
    price_summary: ComparePriceSummary


class CompareResponse(BaseModel):
    items: list[CompareItem]
    invalid_variant_ids: list[UUID] = Field(default_factory=list)
