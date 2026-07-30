"""Seed deterministic data used by the local preview and crawler fixture."""
from alembic import op

revision = "002_seed_preview_data"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        INSERT INTO brands (id, name, slug, official_website)
        VALUES ('00000000-0000-0000-0000-000000000001', '联想', 'lenovo', 'https://example.test')
        ON CONFLICT (slug) DO NOTHING;
        INSERT INTO sources (id, brand_id, name, slug, source_type, base_url)
        VALUES ('00000000-0000-0000-0000-000000000010', '00000000-0000-0000-0000-000000000001', 'Mock Official', 'mock-official', 'official_website', 'https://example.test')
        ON CONFLICT (slug) DO NOTHING;
        INSERT INTO products (id, brand_id, name, slug, model_number, category, status, description)
        VALUES ('00000000-0000-0000-0000-000000000100', '00000000-0000-0000-0000-000000000001', 'ThinkBook 14 Preview', 'thinkbook-14-preview', 'MOCK-001', 'business', 'published', '固定样本预览产品')
        ON CONFLICT (slug) DO NOTHING;
        INSERT INTO product_variants (id, product_id, variant_name, memory_gb, storage_gb, specs, spec_fingerprint, status)
        VALUES ('00000000-0000-0000-0000-000000000101', '00000000-0000-0000-0000-000000000100', '32GB / 1TB', 32, 1024, '{"cpu":"Preview CPU"}', 'preview-001', 'published')
        ON CONFLICT (product_id, spec_fingerprint) DO NOTHING;
        INSERT INTO offers (variant_id, source_id, source_url, source_product_id, list_price, sale_price, availability)
        VALUES ('00000000-0000-0000-0000-000000000101', '00000000-0000-0000-0000-000000000010', 'https://example.test/p/mock-001', 'mock-001', 5499, 5499, 'in_stock')
        ON CONFLICT (variant_id, source_id) DO NOTHING;
        """
    )


def downgrade() -> None:
    op.execute("DELETE FROM offers WHERE source_product_id = 'mock-001'; DELETE FROM product_variants WHERE spec_fingerprint = 'preview-001'; DELETE FROM products WHERE slug = 'thinkbook-14-preview'; DELETE FROM sources WHERE slug = 'mock-official'; DELETE FROM brands WHERE slug = 'lenovo';")
