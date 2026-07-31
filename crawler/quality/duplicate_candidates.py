"""Conservative duplicate rules for the first rollout."""

from __future__ import annotations

from dataclasses import dataclass

from ..adapters.base import ProductObservation


@dataclass(frozen=True)
class DuplicateKey:
    brand: str
    model_number: str
    source_sku: str


def definite_duplicate_key(observation: ProductObservation) -> DuplicateKey | None:
    if not observation.model_number or not observation.source_sku:
        return None
    return DuplicateKey(observation.brand, observation.model_number, observation.source_sku)


def is_definite_duplicate(left: ProductObservation, right: ProductObservation) -> bool:
    left_key = definite_duplicate_key(left)
    return left_key is not None and left_key == definite_duplicate_key(right)

