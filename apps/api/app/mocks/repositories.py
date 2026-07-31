from datetime import UTC, datetime
from decimal import Decimal
from typing import Final
from uuid import UUID

from app.schemas.brand import BrandSummary
from app.schemas.compare import CompareItem, CompareOffer, ComparePriceSummary, CompareProduct
from app.schemas.laptop import LaptopDetail, LaptopSummary

DEMO_BRAND: Final = BrandSummary(id="brand-1", name="联想", slug="lenovo")
DEMO_LAPTOP: Final = LaptopDetail(
    id="product-1",
    slug="demo-laptop",
    name="Demo Laptop",
    brand=DEMO_BRAND,
    category="轻薄本",
    status="published",
    image_urls=[],
    variant_ids=["00000000-0000-0000-0000-000000000001", "00000000-0000-0000-0000-000000000002"],
    variants=[
        {"id": "00000000-0000-0000-0000-000000000001", "variant_name": "Ryzen 7 / 32GB / 1TB"},
        {"id": "00000000-0000-0000-0000-000000000002", "variant_name": "Ryzen 5 / 16GB / 512GB"},
    ],
    updated_at=datetime(2026, 7, 29, 4, 0, tzinfo=UTC),
)


class MockCatalogRepository:
    async def list_laptops(
        self, *, page: int, page_size: int, q: str | None, brand: str | None, category: str | None, sort: str
    ) -> tuple[list[LaptopSummary], int]:
        if q and q.lower() not in DEMO_LAPTOP.name.lower():
            return [], 0
        if brand and brand != DEMO_BRAND.slug:
            return [], 0
        if category and category != DEMO_LAPTOP.category:
            return [], 0
        return [DEMO_LAPTOP], 1

    async def get_laptop(self, slug: str) -> LaptopDetail | None:
        return DEMO_LAPTOP if slug == DEMO_LAPTOP.slug else None

    async def list_brands(self) -> list[BrandSummary]:
        return [DEMO_BRAND]

    async def compare_variants(self, variant_ids: list[UUID]) -> tuple[list[CompareItem], list[UUID]]:
        now = datetime.now(UTC)
        items: list[CompareItem] = []
        invalid: list[UUID] = []
        specs = {
            UUID("00000000-0000-0000-0000-000000000001"): {"cpu": "AMD Ryzen 7 8845H", "gpu": "AMD Radeon 780M", "memory_gb": 32, "storage_gb": 1024, "screen_size_inch": "16.0", "screen_resolution": "2560x1600", "refresh_rate_hz": 120, "panel_type": None, "weight_kg": "1.91", "battery_wh": "84.0", "operating_system": None},
            UUID("00000000-0000-0000-0000-000000000002"): {"cpu": "AMD Ryzen 5 8645H", "gpu": "AMD Radeon 760M", "memory_gb": 16, "storage_gb": 512, "screen_size_inch": "16.0", "screen_resolution": "2560x1600", "refresh_rate_hz": 120, "panel_type": None, "weight_kg": "1.91", "battery_wh": "84.0", "operating_system": None},
        }
        for variant_id in variant_ids:
            if variant_id not in specs:
                invalid.append(variant_id)
                continue
            price = Decimal("6499.00") if variant_id.int % 2 else Decimal("5499.00")
            items.append(CompareItem(
                variant_id=variant_id, product=CompareProduct(slug=DEMO_LAPTOP.slug, name=DEMO_LAPTOP.name, brand=DEMO_BRAND.name),
                variant_name=next(v["variant_name"] for v in DEMO_LAPTOP.variants if v["id"] == str(variant_id)),
                updated_at=now, specs=specs[variant_id], offers=[CompareOffer(source_name="示例官方店", source_type="official", price=price, availability="in_stock", captured_at=now, is_stale=False)],
                price_summary=ComparePriceSummary(current_lowest_price=price, lowest_price_30d=price),
            ))
        return items, invalid
