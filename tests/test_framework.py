from crawler.adapters.base import ProductObservation, SourceManifest, SourceStatus
from crawler.adapters.registry import build_default_registry
from crawler.coordination.idempotency import IdempotencyStore
from crawler.coordination.locks import SourceLockStore
from crawler.quality.duplicate_candidates import is_definite_duplicate
from crawler.quality.validators import assess_observation
from crawler.scheduling.source_health import SourceHealthStore
from crawler.scheduling.source_registry import SourceRegistry
from crawler.scheduling.source_scheduler import SourceScheduler


def _manifest(source_id: str = "test-source") -> SourceManifest:
    return SourceManifest(source_id, "Test", "official_website", ("example.com",))


def test_default_registry_has_five_isolated_sources():
    assert build_default_registry().source_ids() == (
        "lenovo-cn-official",
        "asus-cn-official",
        "hp-cn-official",
        "dell-cn-official",
        "acer-cn-official",
    )


def test_paused_source_cannot_create_task():
    registry = SourceRegistry([_manifest()])
    registry.activate("test-source")
    scheduler = SourceScheduler(registry)
    assert scheduler.create_task("test-source").source_id == "test-source"
    registry.pause("test-source", "manual review")
    assert registry.get("test-source").status is SourceStatus.PAUSED
    try:
        scheduler.create_task("test-source")
    except RuntimeError as exc:
        assert "not active" in str(exc)
    else:
        raise AssertionError("paused source must not be scheduled")


def test_health_store_pauses_only_the_failing_source():
    health = SourceHealthStore()
    results = [health.record_failure("lenovo-cn-official") for _ in range(3)]
    assert results == [False, False, True]
    assert health.should_pause("lenovo-cn-official")
    assert not health.should_pause("asus-cn-official")


def test_normalized_observation_quality_and_conservative_deduplication():
    common = dict(
        brand="Lenovo",
        name="Yoga",
        official_url="https://www.lenovo.com.cn/p/yoga.html",
        model_number="83E3",
        source_sku="83E30001CN",
        memory={"memory_gb": 32},
        price_raw="¥8999",
    )
    left = ProductObservation(source_id="lenovo-cn-official", **common)
    right = ProductObservation(source_id="lenovo-cn-official", **common)
    assert assess_observation(left).state == "draft"
    assert is_definite_duplicate(left, right)
    different_sku = ProductObservation(source_id="lenovo-cn-official", **{**common, "source_sku": "other"})
    assert not is_definite_duplicate(left, different_sku)


def test_coordination_primitives_are_source_scoped():
    locks = SourceLockStore()
    assert locks.acquire("lenovo-cn-official")
    assert not locks.acquire("lenovo-cn-official")
    assert locks.acquire("asus-cn-official")
    keys = IdempotencyStore()
    assert keys.claim("lenovo:job-1")
    assert not keys.claim("lenovo:job-1")
