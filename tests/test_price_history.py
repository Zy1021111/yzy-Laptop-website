from datetime import datetime, timedelta, timezone
from decimal import Decimal

from crawler.adapters.jd.models import Availability, JdOffer, MatchStatus
from crawler.adapters.jd.offer_store import OfferStore


def offer(price, *, variant="variant-1", store="official", availability=Availability.IN_STOCK, observed_at=None):
    return JdOffer(platform="jd", store_id=store, store_name="Official", product_id="product-1", sku_id="sku-1", source_url="https://example.test", sale_price=price, availability=availability, match_status=MatchStatus.MATCHED, variant_id=variant, observed_at=observed_at or datetime.now(timezone.utc), is_active=True)


def test_first_same_drop_stock_and_sources_are_tracked_independently():
    store = OfferStore()
    store.upsert(offer(Decimal("6999.00")))
    store.upsert(offer(Decimal("6999.00")))
    store.upsert(offer(Decimal("6499.00")))
    store.upsert(offer(Decimal("6499.00"), availability=Availability.OUT_OF_STOCK))
    store.upsert(offer(Decimal("6999.00"), store="lenovo-cn-official"))
    assert len(store.price_history.snapshots) == 4
    assert {s.source_id for s in store.price_history.snapshots} == {"official", "lenovo-cn-official"}


def test_history_is_scoped_and_summary_uses_decimal_strings():
    store = OfferStore()
    now = datetime.now(timezone.utc)
    store.upsert(offer(Decimal("6999"), observed_at=now - timedelta(days=6)))
    store.upsert(offer(Decimal("6499"), observed_at=now))
    history = store.history("variant-1", "official", "30d")
    assert [p["price"] for p in history["series"][0]["points"]] == ["6999.00", "6499.00"]
    assert store.summary("variant-1", "official", now)["change_7d"] == "-500.00"
    assert store.summary("variant-1", "official", now)["change_7d_percent"] == "-7.14"


def test_invalid_price_does_not_replace_public_offer():
    store = OfferStore()
    first = store.upsert(offer(Decimal("6999")))
    result = store.upsert(offer(Decimal("0")))
    assert result == first
    assert store.get("official", "product-1", "sku-1").sale_price == Decimal("6999")
    assert len(store.price_history.snapshots) == 1
