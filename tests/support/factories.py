from datetime import UTC, datetime
from decimal import Decimal

from crawler.contracts.observations import ProductObservation


def make_observation(observed_at: str | None = None) -> ProductObservation:
    timestamp = observed_at or "2026-07-29T00:00:00Z"
    return ProductObservation.model_validate(
        {
            "schema_version": 1,
            "parser_version": "mock-1",
            "normalizer_version": "1",
            "observed_at": datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(UTC),
            "source": {
                "source_id": "mock-official",
                "source_type": "official_website",
                "canonical_url": "https://example.test/p/1",
                "source_product_id": "p-1",
            },
            "product_identity": {"brand_family": "Mock", "name": "Demo", "model_number": "M1"},
            "variants": [
                {"source_sku": "sku-16", "specifications": {"memory_gb": 16}, "offers": []}
            ],
            "artifact": {
                "artifact_uri": "artifact://mock/a.gz",
                "raw_hash": "a" * 64,
                "semantic_hash": None,
                "media_type": "text/html",
            },
            "field_provenance": [],
            "quality": {"status": "warning", "completeness_score": Decimal("0.5"), "warnings": []},
        }
    )
