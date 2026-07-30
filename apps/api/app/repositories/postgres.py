from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.schemas.brand import BrandSummary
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

    async def list_laptops(self, *, page: int, page_size: int, q: str | None, sort: str) -> tuple[list[LaptopSummary], int]:
        conn = await self._connect()
        try:
            where = "WHERE p.status = 'published'"
            args: list[Any] = []
            if q:
                args.append(f"%{q}%")
                where += " AND (p.name ILIKE $1 OR p.model_number ILIKE $1 OR b.name ILIKE $1)"
            order = {"name_asc": "p.name ASC", "name_desc": "p.name DESC", "latest": "p.updated_at DESC", "relevance": "p.updated_at DESC", "price_asc": "p.updated_at DESC", "price_desc": "p.updated_at DESC"}[sort]
            total = await conn.fetchval(f"SELECT count(*) FROM products p JOIN brands b ON b.id=p.brand_id {where}", *args)
            offset = (page - 1) * page_size
            args.extend([page_size, offset])
            rows = await conn.fetch(f"SELECT p.id, p.slug, p.name, p.category::text, p.status::text, p.updated_at, b.id AS brand_id, b.name AS brand_name, b.slug AS brand_slug FROM products p JOIN brands b ON b.id=p.brand_id {where} ORDER BY {order} LIMIT ${len(args)-1} OFFSET ${len(args)}", *args)
            return [LaptopSummary(id=str(row["id"]), slug=row["slug"], name=row["name"], brand=self._brand(row), category=row["category"], status=row["status"], updated_at=row["updated_at"]) for row in rows], int(total or 0)
        finally:
            await conn.close()

    async def get_laptop(self, slug: str) -> LaptopDetail | None:
        conn = await self._connect()
        try:
            row = await conn.fetchrow("SELECT p.id, p.slug, p.name, p.category::text, p.status::text, p.updated_at, b.id AS brand_id, b.name AS brand_name, b.slug AS brand_slug FROM products p JOIN brands b ON b.id=p.brand_id WHERE p.slug=$1", slug)
            if row is None:
                return None
            variants = await conn.fetch("SELECT variant_name, memory_gb, storage_gb, specs FROM product_variants WHERE product_id=$1 ORDER BY created_at", row["id"])
            return LaptopDetail(id=str(row["id"]), slug=row["slug"], name=row["name"], brand=self._brand(row), category=row["category"], status=row["status"], image_urls=[], variants=[dict(v) for v in variants], updated_at=row["updated_at"])
        finally:
            await conn.close()

    async def list_brands(self) -> list[BrandSummary]:
        conn = await self._connect()
        try:
            rows = await conn.fetch("SELECT id, name, slug FROM brands WHERE is_active ORDER BY name")
            return [BrandSummary(id=str(row["id"]), name=row["name"], slug=row["slug"]) for row in rows]
        finally:
            await conn.close()

    async def create_crawl_job(self, *, source_id: str, job_type: str, requested_by: str | None) -> str:
        from uuid import uuid4

        conn = await self._connect()
        job_id = str(uuid4())
        try:
            inserted = await conn.fetchval("INSERT INTO crawl_jobs (id, source_id, job_type, requested_by) SELECT $1, id, $3, $4 FROM sources WHERE id::text=$2 OR slug=$2 RETURNING id", job_id, source_id, job_type, requested_by)
            if inserted is None:
                raise ValueError("unknown source")
            return job_id
        finally:
            await conn.close()

    async def ingest_fixture(self, payload: dict[str, Any]) -> None:
        conn = await self._connect()
        try:
            async with conn.transaction():
                source = await conn.fetchrow("SELECT brand_id FROM sources WHERE id::text=$1 OR slug=$1", payload["source_id"])
                if source is None:
                    raise ValueError("unknown source")
                slug = payload["slug"]
                product = await conn.fetchrow("INSERT INTO products (brand_id, name, slug, model_number, category, status) VALUES ($1,$2,$3,$4,$5,'published') ON CONFLICT (slug) DO UPDATE SET name=EXCLUDED.name, last_seen_at=now(), updated_at=now() RETURNING id", source["brand_id"], payload["name"], slug, payload.get("model_number"), payload.get("category", "mainstream"))
                await conn.execute("INSERT INTO product_variants (product_id, variant_name, memory_gb, storage_gb, specs, spec_fingerprint, status) VALUES ($1,$2,$3,$4,$5::jsonb,$6,'published') ON CONFLICT (product_id, spec_fingerprint) DO UPDATE SET updated_at=now()", product["id"], payload.get("variant_name", "Preview configuration"), payload.get("memory_gb"), payload.get("storage_gb"), '{}', payload.get("fingerprint", "preview-observation"))
                await conn.execute("INSERT INTO source_records (source_id, product_id, crawl_job_id, source_url, source_product_id, raw_payload, parse_status, crawled_at) VALUES ((SELECT id FROM sources WHERE id::text=$1 OR slug=$1),$2,$3,$4,$5,$6::jsonb,'parsed',now())", payload["source_id"], product["id"], payload["job_id"], payload["source_url"], payload["source_product_id"], "{}")
                await conn.execute("UPDATE crawl_jobs SET status='completed', success_count=success_count+1, finished_at=now() WHERE id=$1", payload["job_id"])
        finally:
            await conn.close()
