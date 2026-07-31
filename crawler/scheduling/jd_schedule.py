from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from ..adapters.jd.models import JdStore, VerificationStatus


class JdTaskType(StrEnum):
    STORE_DISCOVER = "jd_store_discover"
    CATALOG_INCREMENTAL = "jd_catalog_incremental"
    PRODUCT_REFRESH = "jd_product_refresh"
    OFFER_REFRESH = "jd_offer_refresh"
    STORE_REVALIDATE = "jd_store_revalidate"


@dataclass(frozen=True)
class JdTask:
    task_type: JdTaskType
    store_id: str
    product_id: str | None = None
    sku_id: str | None = None


TASK_INTERVAL_HOURS = {
    JdTaskType.STORE_REVALIDATE: 24 * 30,
    JdTaskType.CATALOG_INCREMENTAL: 24,
    JdTaskType.OFFER_REFRESH: 6,
}


def create_jd_task(task_type: JdTaskType, store: JdStore, product_id: str | None = None, sku_id: str | None = None) -> JdTask:
    if store.verification_status is not VerificationStatus.VERIFIED:
        raise RuntimeError(f"JD store is not verified: {store.store_id}")
    return JdTask(task_type, store.store_id, product_id, sku_id)

