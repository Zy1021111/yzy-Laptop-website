from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from crawler.contracts.observations import Money, ProductObservation


def test_money_rejects_float() -> None:
    with pytest.raises(ValidationError):
        Money(amount=6999.0, currency="CNY")


def test_observation_round_trips_multiple_variants() -> None:
    value = ProductObservation.model_validate(
        {
            "schema_version": 1,
            "parser_version": "mock-1",
            "normalizer_version": "1",
            "observed_at": datetime(2026, 7, 29, tzinfo=UTC),
            "source": {
                "source_id": "mock-official",
                "source_type": "official_website",
                "canonical_url": "https://example.test/p/1",
                "source_product_id": "p-1",
            },
            "product_identity": {"brand_family": "Mock", "name": "Demo", "model_number": "M1"},
            "variants": [
                {"source_sku": "sku-16", "specifications": {"memory_gb": 16}, "offers": []},
                {"source_sku": "sku-32", "specifications": {"memory_gb": 32}, "offers": []},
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
    assert [item.source_sku for item in value.variants] == ["sku-16", "sku-32"]
