"""Publication gate for human review."""

from __future__ import annotations

from ..adapters.base import ProductObservation
from .validators import QualityAssessment, assess_observation


def publication_assessment(observation: ProductObservation) -> QualityAssessment:
    """Return the review state; this function never auto-publishes."""
    return assess_observation(observation)

