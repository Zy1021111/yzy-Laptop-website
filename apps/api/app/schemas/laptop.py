from datetime import datetime

from pydantic import BaseModel

from app.schemas.brand import BrandSummary


class LaptopSummary(BaseModel):
    id: str
    slug: str
    name: str
    brand: BrandSummary
    category: str
    status: str
    updated_at: datetime
    variant_ids: list[str] = []


class LaptopDetail(LaptopSummary):
    image_urls: list[str]
    variants: list[dict[str, object]]
