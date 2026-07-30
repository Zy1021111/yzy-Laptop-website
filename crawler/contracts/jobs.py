from enum import StrEnum

from pydantic import AwareDatetime, Field

from crawler.contracts.base import ContractModel


class SourceType(StrEnum):
    OFFICIAL_WEBSITE = "official_website"
    OFFICIAL_STORE = "official_store"


class FetchMode(StrEnum):
    HTTP = "http"
    BROWSER = "browser"


class CrawlMode(StrEnum):
    INCREMENTAL = "incremental"
    FULL = "full"
    PRODUCT = "product"
    RETRY = "retry"


class QualityStatus(StrEnum):
    VALID = "valid"
    WARNING = "warning"
    INVALID = "invalid"


class Availability(StrEnum):
    IN_STOCK = "in_stock"
    OUT_OF_STOCK = "out_of_stock"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"


class ProcessingStage(StrEnum):
    QUEUED = "queued"
    FETCHED = "fetched"
    PROCESSED = "processed"
    SUBMISSION_READY = "submission_ready"
    COMPLETED = "completed"


class PageState(ContractModel):
    etag: str | None = None
    last_modified: str | None = None
    artifact_uri: str | None = None
    raw_hash: str | None = None
    semantic_hash: str | None = None
    parser_version: str | None = None
    normalizer_version: str | None = None
    last_status: str | None = None


class SourceJob(ContractModel):
    job_id: str
    source_id: str
    mode: CrawlMode
    requested_at: AwareDatetime
    schema_version: int = Field(default=1, ge=1)


class ProductJob(ContractModel):
    job_id: str
    task_id: str
    source_id: str
    canonical_url: str
    source_product_id: str
    fetch_mode: FetchMode
    attempt: int = Field(default=0, ge=0)
    schema_version: int = Field(default=1, ge=1)


class JobEvent(ContractModel):
    event_type: str
    occurred_at: AwareDatetime
    detail: str | None = None


class ProcessingCheckpoint(ContractModel):
    job_id: str
    task_id: str
    source_id: str
    canonical_url: str
    stage: ProcessingStage
    artifact_uri: str | None = None
    pending_observation_uri: str | None = None
    updated_at: AwareDatetime
