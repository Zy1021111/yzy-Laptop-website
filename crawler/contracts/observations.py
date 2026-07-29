from decimal import Decimal, InvalidOperation
from enum import StrEnum

from pydantic import AwareDatetime, Field, field_validator

from crawler.contracts.base import ContractModel
from crawler.contracts.jobs import Availability, QualityStatus, SourceType


class Money(ContractModel):
    amount: Decimal = Field(gt=0)
    currency: str = Field(pattern=r"^[A-Z]{3}$")

    @field_validator("amount", mode="before")
    @classmethod
    def reject_float(cls, value: object) -> Decimal | object:
        if isinstance(value, float):
            raise ValueError("money amount must not be a float")
        if isinstance(value, (str, int, Decimal)):
            try:
                return Decimal(str(value))
            except InvalidOperation as exc:
                raise ValueError("money amount must be decimal-compatible") from exc
        return value


class SourceRef(ContractModel):
    source_id: str = Field(min_length=1)
    source_type: SourceType
    canonical_url: str = Field(min_length=1)
    source_product_id: str = Field(min_length=1)


class ProductIdentity(ContractModel):
    brand_family: str = Field(min_length=1)
    name: str = Field(min_length=1)
    model_number: str | None = None
    category: str | None = None


class CpuSpec(ContractModel):
    brand: str | None = None
    series: str | None = None
    model: str | None = None
    raw_text: str | None = None


class GpuSpec(ContractModel):
    brand: str | None = None
    model: str | None = None
    raw_text: str | None = None


class ScreenSpec(ContractModel):
    size_inch: Decimal | None = Field(default=None, gt=0, le=100)
    resolution: str | None = None
    refresh_rate_hz: int | None = Field(default=None, gt=0, le=2000)


class HardwareSpecifications(ContractModel):
    cpu: CpuSpec | None = None
    gpu: GpuSpec | None = None
    memory_gb: int | None = Field(default=None, gt=0, le=2048)
    storage_gb: int | None = Field(default=None, gt=0, le=100_000)
    screen: ScreenSpec | None = None
    weight_kg: Decimal | None = Field(default=None, gt=0, le=100)
    extra_specs: dict[str, str] = Field(default_factory=dict)


class Offer(ContractModel):
    price: Money | None = None
    availability: Availability = Availability.UNKNOWN
    observed_at: AwareDatetime


class VariantObservation(ContractModel):
    source_sku: str | None = None
    specifications: HardwareSpecifications
    offers: list[Offer] = Field(default_factory=list)


class ArtifactRef(ContractModel):
    artifact_uri: str = Field(min_length=1)
    raw_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    semantic_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    media_type: str = Field(min_length=1)


class ProvenanceMethod(StrEnum):
    EXACT = "exact"
    DERIVED = "derived"


class FieldProvenance(ContractModel):
    field_path: str = Field(min_length=1)
    raw_value: str
    locator: str = Field(min_length=1)
    method: ProvenanceMethod


class QualityResult(ContractModel):
    status: QualityStatus
    completeness_score: Decimal = Field(ge=0, le=1)
    warnings: list[str] = Field(default_factory=list)


class ProductObservation(ContractModel):
    schema_version: int = Field(default=1, ge=1)
    parser_version: str = Field(min_length=1)
    normalizer_version: str = Field(min_length=1)
    observed_at: AwareDatetime
    source: SourceRef
    product_identity: ProductIdentity
    variants: list[VariantObservation] = Field(min_length=1)
    artifact: ArtifactRef
    field_provenance: list[FieldProvenance] = Field(default_factory=list)
    quality: QualityResult
