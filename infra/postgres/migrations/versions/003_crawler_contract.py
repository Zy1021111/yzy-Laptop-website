"""Add idempotency support and the fixed Lenovo fixture source."""
from alembic import op

revision = "003_crawler_contract"
down_revision = "002_seed_preview_data"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS source_records_source_product_uq ON source_records (source_id, source_product_id) WHERE source_product_id IS NOT NULL;")
    op.execute("INSERT INTO sources (id, brand_id, name, slug, source_type, base_url) SELECT '00000000-0000-0000-0000-000000000011', id, 'Mock Lenovo Official', 'mock-lenovo-official', 'official_website', 'https://fixture.local/lenovo' FROM brands WHERE slug='lenovo' ON CONFLICT (slug) DO NOTHING;")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS source_records_source_product_uq;")
