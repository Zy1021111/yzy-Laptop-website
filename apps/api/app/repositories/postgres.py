from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from app.schemas.brand import BrandSummary
from app.schemas.compare import CompareItem, CompareOffer, ComparePriceSummary, CompareProduct
from app.schemas.crawl import CrawlObservation, CrawlSubmitResponse
from app.schemas.laptop import LaptopDetail, LaptopSummary


def _driver_url(url: str) -> str:
    return url.replace("postgresql+asyncpg://", "postgresql://", 1)


class PostgresCatalogRepository:
    def __init__(self, database_url: str) -> None:
        self.database_url = _driver_url(database_url)

    async def _connect(self) -> Any:
        import asyncpg

        return await asyncpg.connect(self.database_url)

    @staticmethod
    def _brand(row: Any) -> BrandSummary:
        return BrandSummary(id=str(row["brand_id"]), name=row["brand_name"], slug=row["brand_slug"])

    async def list_laptops(
        self, *, page: int, page_size: int, q: str | None, brand: str | None, category: str | None, sort: str
    ) -> tuple[list[LaptopSummary], int]:
        conn = await self._connect()
        try:
            where = "WHERE p.status = 'published'"
            args: list[Any] = []
            if q:
                args.append(f"%{q}%")
                where += " AND (p.name ILIKE $1 OR p.model_number ILIKE $1 OR b.name ILIKE $1)"
            if brand:
                args.append(brand)
                where += f" AND b.slug = ${len(args)}"
            if category:
                args.append(category)
                where += f" AND p.category::text = ${len(args)}"
            order = {
                "name_asc": "p.name ASC",
                "name_desc": "p.name DESC",
                "latest": "p.updated_at DESC",
                "relevance": "p.updated_at DESC",
                "price_asc": "p.updated_at DESC",
                "price_desc": "p.updated_at DESC",
            }[sort]
            total = await conn.fetchval(
                f"SELECT count(*) FROM products p JOIN brands b ON b.id=p.brand_id {where}", *args
            )
            offset = (page - 1) * page_size
            args.extend([page_size, offset])
            rows = await conn.fetch(
                f"SELECT p.id, p.slug, p.name, p.category::text, p.status::text, p.updated_at, b.id AS brand_id, b.name AS brand_name, b.slug AS brand_slug, COALESCE(array_agg(v.id) FILTER (WHERE v.id IS NOT NULL), '{{}}') AS variant_ids FROM products p JOIN brands b ON b.id=p.brand_id LEFT JOIN product_variants v ON v.product_id=p.id AND v.status='published' {where} GROUP BY p.id, b.id ORDER BY {order} LIMIT ${len(args) - 1} OFFSET ${len(args)}",
                *args,
            )
            return [
                LaptopSummary(
                    id=str(row["id"]),
                    slug=row["slug"],
                    name=row["name"],
                    brand=self._brand(row),
                    category=row["category"],
                    status=row["status"],
                    updated_at=row["updated_at"],
                    variant_ids=[str(value) for value in row["variant_ids"]],
                )
                for row in rows
            ], int(total or 0)
        finally:
            await conn.close()

    async def get_laptop(self, slug: str) -> LaptopDetail | None:
        conn = await self._connect()
        try:
            row = await conn.fetchrow(
                "SELECT p.id, p.slug, p.name, p.category::text, p.status::text, p.updated_at, b.id AS brand_id, b.name AS brand_name, b.slug AS brand_slug FROM products p JOIN brands b ON b.id=p.brand_id WHERE p.slug=$1",
                slug,
            )
            if row is None:
                return None
            variants = await conn.fetch(
                "SELECT v.variant_name, v.source_sku, v.cpu_brand, v.cpu_series, v.cpu_model, v.memory_gb, v.storage_gb, v.screen_size_inch, v.screen_resolution, v.refresh_rate_hz, v.weight_kg, v.specs, o.currency, o.sale_price, o.availability::text FROM product_variants v LEFT JOIN offers o ON o.variant_id=v.id WHERE v.product_id=$1 ORDER BY v.created_at",
                row["id"],
            )
            return LaptopDetail(
                id=str(row["id"]),
                slug=row["slug"],
                name=row["name"],
                brand=self._brand(row),
                category=row["category"],
                status=row["status"],
                image_urls=[],
                variants=[dict(v) for v in variants],
                updated_at=row["updated_at"],
            )
        finally:
            await conn.close()

    async def list_brands(self) -> list[BrandSummary]:
        conn = await self._connect()
        try:
            rows = await conn.fetch(
                "SELECT id, name, slug FROM brands WHERE is_active ORDER BY name"
            )
            return [
                BrandSummary(id=str(row["id"]), name=row["name"], slug=row["slug"]) for row in rows
            ]
        finally:
            await conn.close()

    async def compare_variants(self, variant_ids: list[UUID]) -> tuple[list[CompareItem], list[UUID]]:
        conn = await self._connect()
        try:
            rows = await conn.fetch(
                """SELECT v.id AS variant_id, v.variant_name, v.updated_at AS variant_updated_at,
                    v.cpu_brand, v.cpu_series, v.cpu_model, v.gpu_brand, v.gpu_model, v.memory_gb, v.storage_gb,
                    v.screen_size_inch, v.screen_resolution, v.refresh_rate_hz, v.panel_type,
                    v.weight_kg, v.battery_wh, v.operating_system, p.slug, p.name,
                    p.primary_image_url, b.name AS brand_name, p.updated_at,
                    o.source_id, s.name AS source_name, s.source_type::text, o.sale_price,
                    o.availability::text, o.source_url, o.updated_at AS offer_updated_at,
                    ph.lowest_price_30d
                FROM product_variants v JOIN products p ON p.id=v.product_id
                JOIN brands b ON b.id=p.brand_id
                LEFT JOIN offers o ON o.variant_id=v.id AND o.is_active
                LEFT JOIN sources s ON s.id=o.source_id
                LEFT JOIN LATERAL (SELECT MIN(price) AS lowest_price_30d FROM price_snapshots
                    WHERE variant_id=v.id AND availability='in_stock' AND price IS NOT NULL
                    AND captured_at >= now() - interval '30 days') ph ON true
                WHERE v.id = ANY($1::uuid[]) AND v.status='published' AND p.status='published'
                ORDER BY v.created_at, o.updated_at DESC""",
                variant_ids,
            )
            grouped: dict[UUID, list[Any]] = {}
            for row in rows:
                grouped.setdefault(row["variant_id"], []).append(row)
            invalid = [variant_id for variant_id in variant_ids if variant_id not in grouped]
            items: list[CompareItem] = []
            now = datetime.now(UTC)
            for variant_id, variant_rows in grouped.items():
                first = variant_rows[0]
                offers = []
                for row in variant_rows:
                    if row["source_name"] is None:
                        continue
                    captured_at = row["offer_updated_at"]
                    offers.append(CompareOffer(source_name=row["source_name"], source_type=row["source_type"], price=row["sale_price"], availability=row["availability"], url=row["source_url"], captured_at=captured_at, is_stale=not captured_at or now - captured_at > timedelta(hours=24)))
                valid_prices = [offer.price for offer in offers if offer.price is not None and offer.availability == "in_stock"]
                items.append(CompareItem(variant_id=variant_id, product=CompareProduct(slug=first["slug"], name=first["name"], brand=first["brand_name"], primary_image_url=first["primary_image_url"]), variant_name=first["variant_name"], updated_at=first["variant_updated_at"], specs={"cpu": " ".join(filter(None, [first["cpu_brand"], first["cpu_series"], first["cpu_model"]])) or None, "gpu": " ".join(filter(None, [first["gpu_brand"], first["gpu_model"]])) or None, "memory_gb": first["memory_gb"], "storage_gb": first["storage_gb"], "screen_size_inch": first["screen_size_inch"], "screen_resolution": first["screen_resolution"], "refresh_rate_hz": first["refresh_rate_hz"], "panel_type": first["panel_type"], "weight_kg": first["weight_kg"], "battery_wh": first["battery_wh"], "operating_system": first["operating_system"]}, offers=offers, price_summary=ComparePriceSummary(current_lowest_price=min(valid_prices) if valid_prices else None, lowest_price_30d=first["lowest_price_30d"]),))
            return items, invalid
        finally:
            await conn.close()

    async def create_crawl_job(
        self, *, source_id: str, job_type: str, requested_by: str | None
    ) -> str:
        from uuid import uuid4

        conn = await self._connect()
        job_id = str(uuid4())
        try:
            inserted = await conn.fetchval(
                "INSERT INTO crawl_jobs (id, source_id, job_type, requested_by) SELECT $1, id, $3, $4 FROM sources WHERE id::text=$2 OR slug=$2 RETURNING id",
                job_id,
                source_id,
                job_type,
                requested_by,
            )
            if inserted is None:
                raise ValueError("unknown source")
            return job_id
        finally:
            await conn.close()

    async def ingest_observation(self, observation: CrawlObservation) -> CrawlSubmitResponse:
        conn = await self._connect()
        try:
            async with conn.transaction():
                brand_slug = (
                    re.sub(r"[^a-z0-9]+", "-", observation.product.brand.lower()).strip("-")
                    or "brand"
                )
                brand = await conn.fetchrow(
                    "INSERT INTO brands (name, slug) VALUES ($1,$2) ON CONFLICT (slug) DO UPDATE SET name=EXCLUDED.name, updated_at=now() RETURNING id",
                    observation.product.brand,
                    brand_slug,
                )
                source = await conn.fetchrow(
                    "INSERT INTO sources (brand_id, name, slug, source_type, base_url) VALUES ($1,$2,$3,$4,$5) ON CONFLICT (slug) DO UPDATE SET brand_id=EXCLUDED.brand_id, base_url=EXCLUDED.base_url, updated_at=now() RETURNING id",
                    brand["id"],
                    observation.source.slug.replace("-", " ").title(),
                    observation.source.slug,
                    observation.source.type,
                    observation.source.url,
                )
                product_slug = f"{brand_slug}-{re.sub(r'[^a-z0-9]+', '-', observation.product.name.lower()).strip('-')}"
                existing = await conn.fetchval(
                    "SELECT id FROM products WHERE slug=$1", product_slug
                )
                product = await conn.fetchrow(
                    "INSERT INTO products (brand_id, name, slug, model_number, category, status, primary_image_url) VALUES ($1,$2,$3,$4,$5,'published',$6) ON CONFLICT (slug) DO UPDATE SET name=EXCLUDED.name, model_number=EXCLUDED.model_number, category=EXCLUDED.category, primary_image_url=EXCLUDED.primary_image_url, last_seen_at=now(), updated_at=now() RETURNING id",
                    brand["id"],
                    observation.product.name,
                    product_slug,
                    observation.product.model_number,
                    observation.product.category,
                    observation.product.primary_image_url,
                )
                variant = await conn.fetchrow(
                    "INSERT INTO product_variants (product_id, source_sku, variant_name, cpu_brand, cpu_series, cpu_model, memory_gb, storage_gb, screen_size_inch, screen_resolution, refresh_rate_hz, weight_kg, specs, spec_fingerprint, status) VALUES ($1,$2,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12::jsonb,$2,'published') ON CONFLICT (product_id, spec_fingerprint) DO UPDATE SET source_sku=EXCLUDED.source_sku, cpu_brand=EXCLUDED.cpu_brand, cpu_series=EXCLUDED.cpu_series, cpu_model=EXCLUDED.cpu_model, memory_gb=EXCLUDED.memory_gb, storage_gb=EXCLUDED.storage_gb, screen_size_inch=EXCLUDED.screen_size_inch, screen_resolution=EXCLUDED.screen_resolution, refresh_rate_hz=EXCLUDED.refresh_rate_hz, weight_kg=EXCLUDED.weight_kg, updated_at=now() RETURNING id",
                    product["id"],
                    observation.variant.source_sku,
                    observation.variant.cpu_brand,
                    observation.variant.cpu_series,
                    observation.variant.cpu_model,
                    observation.variant.memory_gb,
                    observation.variant.storage_gb,
                    observation.variant.screen_size_inch,
                    observation.variant.screen_resolution,
                    observation.variant.refresh_rate_hz,
                    observation.variant.weight_kg,
                    json.dumps({"source": observation.source.url}),
                )
                price = (
                    observation.offer.sale_price if observation.offer.sale_price is not None else 0
                )
                offer = await conn.fetchrow(
                    "INSERT INTO offers (variant_id, source_id, source_url, source_product_id, currency, list_price, sale_price, availability) VALUES ($1,$2,$3,$4,$5,$6,$7,$8) ON CONFLICT (variant_id, source_id) DO UPDATE SET source_url=EXCLUDED.source_url, currency=EXCLUDED.currency, list_price=EXCLUDED.list_price, sale_price=EXCLUDED.sale_price, availability=EXCLUDED.availability, last_crawled_at=now(), updated_at=now() RETURNING id",
                    variant["id"],
                    source["id"],
                    observation.source.url,
                    observation.variant.source_sku,
                    observation.offer.currency,
                    price,
                    observation.offer.sale_price,
                    observation.offer.availability,
                )
                record = await conn.fetchrow(
                    "INSERT INTO source_records (source_id, product_id, variant_id, crawl_job_id, source_url, source_product_id, raw_payload, page_hash, parse_status, crawled_at) VALUES ($1,$2,$3,$4,$5,$6,$7::jsonb,$8,'parsed',now()) ON CONFLICT (source_id, source_product_id) WHERE source_product_id IS NOT NULL DO UPDATE SET product_id=EXCLUDED.product_id, variant_id=EXCLUDED.variant_id, crawl_job_id=EXCLUDED.crawl_job_id, raw_payload=EXCLUDED.raw_payload, page_hash=EXCLUDED.page_hash, parse_status='parsed', crawled_at=now() RETURNING id",
                    source["id"],
                    product["id"],
                    variant["id"],
                    observation.job_id,
                    observation.source.url,
                    observation.variant.source_sku,
                    json.dumps(observation.raw_record.raw_payload),
                    observation.raw_record.page_hash,
                )
                await conn.execute(
                    "UPDATE crawl_jobs SET status='completed', success_count=success_count+1, finished_at=now() WHERE id=$1",
                    observation.job_id,
                )
                return CrawlSubmitResponse(
                    product_id=str(product["id"]),
                    variant_id=str(variant["id"]),
                    offer_id=str(offer["id"]),
                    source_record_id=str(record["id"]),
                    status="updated" if existing else "created",
                )
        finally:
            await conn.close()

    async def update_job_status(
        self, job_id: str, status: str, error_message: str | None = None
    ) -> None:
        conn = await self._connect()
        try:
            if status == "running":
                await conn.execute(
                    "UPDATE crawl_jobs SET status='running', started_at=COALESCE(started_at, now()), updated_at=now() WHERE id=$1",
                    job_id,
                )
            elif status == "failed":
                await conn.execute(
                    "UPDATE crawl_jobs SET status='failed', finished_at=now(), metadata=jsonb_set(metadata, '{error}', to_jsonb($2::text)), updated_at=now() WHERE id=$1",
                    job_id,
                    error_message or "crawler failed",
                )
        finally:
            await conn.close()
