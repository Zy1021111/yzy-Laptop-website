from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from app.schemas.compare import CompareItem


class CompareRepository(Protocol):
    async def compare_variants(self, variant_ids: Sequence[UUID]) -> tuple[list[CompareItem], list[UUID]]: ...
