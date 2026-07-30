from pydantic import AwareDatetime, Field

from crawler.contracts.base import ContractModel


class CrawlReport(ContractModel):
    job_id: str
    source_id: str
    started_at: AwareDatetime
    ended_at: AwareDatetime
    discovered: int = Field(default=0, ge=0)
    succeeded: int = Field(default=0, ge=0)
    skipped: int = Field(default=0, ge=0)
    warnings: int = Field(default=0, ge=0)
    failed: int = Field(default=0, ge=0)
    failure_reasons: dict[str, int] = Field(default_factory=dict)
