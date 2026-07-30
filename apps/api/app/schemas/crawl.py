from typing import Literal

from pydantic import BaseModel, Field


class CrawlJobRequest(BaseModel):
    source_id: str = "mock-official"
    job_type: Literal["full", "incremental", "single_product"] = "single_product"


class CrawlJobResponse(BaseModel):
    job_id: str
    status: str = "queued"


class CrawlObservation(BaseModel):
    job_id: str
    source_id: str
    source_product_id: str
    source_url: str
    slug: str = Field(min_length=1)
    name: str = Field(min_length=1)
    model_number: str | None = None
    category: str = "mainstream"
    variant_name: str = "Preview configuration"
    memory_gb: int | None = None
    storage_gb: int | None = None
    fingerprint: str = "preview-observation"
