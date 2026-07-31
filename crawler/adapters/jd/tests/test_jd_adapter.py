import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from crawler.adapters.jd import JdPlatformAdapter
from crawler.adapters.jd.models import ExistingVariant, JdStore, MatchStatus, VerificationStatus
from crawler.adapters.jd.offer_store import OfferStore
from crawler.adapters.jd.product_matcher import match_product
from crawler.adapters.jd.product_parser import parse_product
from crawler.adapters.jd.store_validator import validate_store
from crawler.quality.jd_offer_validator import validate_jd_offer
from crawler.scheduling.jd_schedule import JdTaskType, create_jd_task


FIXTURES = Path(__file__).parents[1] / "fixtures"


def _store(status=VerificationStatus.PENDING):
    return JdStore(
        "fixture-lenovo-official",
        "联想京东自营官方旗舰店",
        "Lenovo",
        "https://mall.jd.com/fixture-lenovo-official",
        "https://www.lenovo.com.cn/authorized-jd",
        status,
    )


def test_store_validator_rejects_non_whitelisted_store():
    html = (FIXTURES / "store-page.html").read_text(encoding="utf-8")
    assert validate_store(_store(), html).status is VerificationStatus.VERIFIED
    rejected = _store()
    rejected.store_id = "third-party-store"
    result = validate_store(rejected, html)
    assert result.status is VerificationStatus.REJECTED


def test_catalog_only_discovers_laptop_items():
    store = _store(VerificationStatus.VERIFIED)
    html = (FIXTURES / "catalog-page.html").read_text(encoding="utf-8")
    items = JdPlatformAdapter().discover(html, store)
    assert [(item.product_id, item.sku_id) for item in items] == [("100001", "200001")]


def test_catalog_rejects_unverified_store():
    html = (FIXTURES / "catalog-page.html").read_text(encoding="utf-8")
    try:
        JdPlatformAdapter().discover(html, _store())
    except RuntimeError as exc:
        assert "not verified" in str(exc)
    else:
        raise AssertionError("unverified store must not be crawled")


def test_product_parser_separates_display_and_conditional_prices():
    html = (FIXTURES / "product-page.html").read_text(encoding="utf-8")
    product = parse_product(html, "https://item.jd.com/100001.html")
    expected = json.loads((FIXTURES / "expected-offer.json").read_text(encoding="utf-8"))
    assert product.price.display_price == Decimal(expected["display_price"])
    assert product.price.list_price == Decimal("7299.00")
    assert product.price.coupon_price == Decimal("6799.00")
    assert product.price.installment_price == Decimal("583.25")
    assert product.availability.value == expected["availability"]


def test_matcher_requires_exact_model_or_configuration():
    product = parse_product((FIXTURES / "product-page.html").read_text(encoding="utf-8"), "https://item.jd.com/100001.html")
    variant = ExistingVariant("product-1", "variant-1", "Lenovo", model_number="YOGA-16-2024")
    result = match_product(product, [variant])
    assert result.status is MatchStatus.MATCHED
    assert result.method == "exact_model_number"
    name_only = ExistingVariant("product-2", "variant-2", "Lenovo", model_number="OTHER")
    assert match_product(product, [name_only]).status is MatchStatus.CANDIDATE


def test_offer_upsert_is_idempotent_and_unverified_offer_is_hidden():
    adapter = JdPlatformAdapter()
    product = adapter.parse((FIXTURES / "product-page.html").read_text(encoding="utf-8"), "https://item.jd.com/100001.html")
    match = adapter.match(product, [ExistingVariant("product-1", "variant-1", "Lenovo", model_number="YOGA-16-2024")])
    offer = adapter.normalize_offer(product, match)
    store = OfferStore()
    store.upsert(offer)
    store.upsert(offer)
    assert len(store) == 1
    assert validate_jd_offer(offer, _store(VerificationStatus.VERIFIED)).is_displayable
    assert not validate_jd_offer(offer, _store()).is_displayable


def test_stale_offer_and_unverified_store_cannot_schedule():
    adapter = JdPlatformAdapter()
    product = adapter.parse((FIXTURES / "product-page.html").read_text(encoding="utf-8"), "https://item.jd.com/100001.html")
    match = adapter.match(product, [ExistingVariant("product-1", "variant-1", "Lenovo", model_number="YOGA-16-2024")])
    offer = adapter.normalize_offer(product, match)
    stale = offer.__class__(**{**offer.__dict__, "observed_at": datetime.now(timezone.utc) - timedelta(hours=25)})
    assert not validate_jd_offer(stale, _store(VerificationStatus.VERIFIED)).is_displayable
    try:
        create_jd_task(JdTaskType.OFFER_REFRESH, _store())
    except RuntimeError:
        pass
    else:
        raise AssertionError("unverified store must not be scheduled")
