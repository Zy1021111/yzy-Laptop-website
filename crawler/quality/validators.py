"""Quality metrics that do not publish or persist data themselves."""

from __future__ import annotations

from dataclasses import dataclass

from ..adapters.base import ProductObservation


@dataclass(frozen=True)
class QualityAssessment:
    completeness: float
    missing_fields: tuple[str, ...]
    state: str


def assess_observation(observation: ProductObservation) -> QualityAssessment:
    checks = {
        "brand": bool(observation.brand),
        "name": bool(observation.name),
        "official_url": bool(observation.official_url),
        "model_number_or_sku": bool(observation.model_number or observation.source_sku),
        "configuration": any((observation.cpu, observation.gpu, observation.memory, observation.storage, observation.screen)),
        "price_or_availability": bool(observation.price_raw or observation.availability),
    }
    missing = tuple(key for key, present in checks.items() if not present)
    score = (len(checks) - len(missing)) / len(checks)
    state = "draft" if score >= 0.90 else "warning" if score >= 0.60 else "invalid"
    return QualityAssessment(score, missing, state)

