from typing import Literal

from pydantic import BaseModel, Field


class CrawlJobRequest(BaseModel):
    source_id: str = "mock-lenovo-official"
    job_type: Literal["full", "incremental", "single_product"] = "single_product"


class CrawlJobResponse(BaseModel):
    job_id: str
    status: str = "queued"


class CrawlSource(BaseModel):
    slug: str
    type: Literal["official_website", "official_store"]
    url: str


class CrawlProduct(BaseModel):
    brand: str
    name: str
    model_number: str | None = None
    category: str = "mainstream"
    primary_image_url: str | None = None


class CrawlVariant(BaseModel):
    source_sku: str
    cpu_brand: str | None = None
    cpu_series: str | None = None
    cpu_model: str | None = None
    memory_gb: int | None = None
    storage_gb: int | None = None
    screen_size_inch: float | None = None
    screen_resolution: str | None = None
    refresh_rate_hz: int | None = None
    weight_kg: float | None = None


class CrawlOffer(BaseModel):
    currency: str = "CNY"
    sale_price: float | None = None
    availability: Literal["in_stock", "out_of_stock", "preorder", "discontinued", "unknown"] = (
        "unknown"
    )


class CrawlRawRecord(BaseModel):
    page_hash: str | None = None
    raw_payload: dict[str, object] = Field(default_factory=dict)


class CrawlObservation(BaseModel):
    job_id: str
    source: CrawlSource
    product: CrawlProduct
    variant: CrawlVariant
    offer: CrawlOffer
    raw_record: CrawlRawRecord


class CrawlSubmitResponse(BaseModel):
    product_id: str
    variant_id: str
    offer_id: str
    source_record_id: str
    status: Literal["created", "updated"]


class CrawlStatusUpdate(BaseModel):
    status: Literal["running", "completed", "failed"]
    error_message: str | None = None
