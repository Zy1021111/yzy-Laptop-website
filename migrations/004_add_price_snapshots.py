"""Database contract for price snapshots; migration runner is not in this repo yet."""

revision = "004_add_price_snapshots"
down_revision = "003"

UPGRADE_SQL = """
CREATE TABLE price_snapshots (
    id UUID PRIMARY KEY,
    offer_id UUID NOT NULL REFERENCES offers(id),
    variant_id UUID NOT NULL REFERENCES product_variants(id),
    source_id UUID NOT NULL REFERENCES sources(id),
    price NUMERIC(12, 2),
    currency CHAR(3) NOT NULL,
    availability offer_availability NOT NULL,
    price_scope VARCHAR(50) NOT NULL,
    captured_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX ix_price_snapshots_offer_captured ON price_snapshots (offer_id, captured_at DESC);
CREATE INDEX ix_price_snapshots_variant_captured ON price_snapshots (variant_id, captured_at DESC);
CREATE INDEX ix_price_snapshots_source_captured ON price_snapshots (source_id, captured_at DESC);
"""

DOWNGRADE_SQL = "DROP TABLE price_snapshots;"
