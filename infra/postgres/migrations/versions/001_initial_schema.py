"""Create the laptop catalog schema."""
from alembic import op

revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


UP = r'''
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TYPE product_category AS ENUM ('thin_light','gaming','business','creator','2_in_1','mainstream');
CREATE TYPE product_status AS ENUM ('draft','published','hidden','archived');
CREATE TYPE offer_availability AS ENUM ('in_stock','out_of_stock','preorder','discontinued','unknown');
CREATE TYPE source_type AS ENUM ('official_website','official_store');
CREATE TYPE parse_status AS ENUM ('pending','parsed','warning','failed','ignored');
CREATE TYPE crawl_job_type AS ENUM ('full','incremental','single_product');
CREATE TYPE crawl_job_status AS ENUM ('queued','running','completed','failed','cancelled');

CREATE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN NEW.updated_at = now(); RETURN NEW; END $$;

CREATE TABLE brands (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), name varchar(100) NOT NULL,
    slug varchar(120) NOT NULL, official_website text, logo_url text, description text,
    is_active boolean NOT NULL DEFAULT true, created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT brands_slug_key UNIQUE (slug), CONSTRAINT brands_name_key UNIQUE (name)
);
CREATE TABLE products (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), brand_id uuid NOT NULL REFERENCES brands(id) ON DELETE RESTRICT,
    name varchar(255) NOT NULL, slug varchar(300) NOT NULL UNIQUE, model_number varchar(255),
    category product_category NOT NULL, description text, status product_status NOT NULL DEFAULT 'draft',
    primary_image_url text, released_at date, first_seen_at timestamptz NOT NULL DEFAULT now(),
    last_seen_at timestamptz NOT NULL DEFAULT now(), created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(), CONSTRAINT products_seen_order_ck CHECK (last_seen_at >= first_seen_at)
);
CREATE UNIQUE INDEX products_brand_model_uq ON products (brand_id, lower(model_number)) WHERE model_number IS NOT NULL;
CREATE TABLE product_variants (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), product_id uuid NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    source_sku varchar(255), variant_name varchar(255) NOT NULL, cpu_brand varchar(50), cpu_series varchar(100), cpu_model varchar(100),
    gpu_brand varchar(50), gpu_model varchar(100), memory_gb smallint, memory_type varchar(50), storage_gb integer, storage_type varchar(50),
    screen_size_inch numeric(4,1), screen_resolution varchar(30), refresh_rate_hz smallint, panel_type varchar(50), weight_kg numeric(4,2),
    battery_wh numeric(5,1), operating_system varchar(100), specs jsonb NOT NULL DEFAULT '{}'::jsonb, spec_fingerprint varchar(64) NOT NULL,
    status product_status NOT NULL DEFAULT 'draft', created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT variants_specs_object_ck CHECK (jsonb_typeof(specs) = 'object'),
    CONSTRAINT variants_positive_specs_ck CHECK ((memory_gb IS NULL OR memory_gb > 0) AND (storage_gb IS NULL OR storage_gb > 0) AND (screen_size_inch IS NULL OR screen_size_inch > 0) AND (refresh_rate_hz IS NULL OR refresh_rate_hz > 0) AND (weight_kg IS NULL OR weight_kg > 0) AND (battery_wh IS NULL OR battery_wh > 0)),
    CONSTRAINT variants_product_fingerprint_uq UNIQUE (product_id, spec_fingerprint),
    CONSTRAINT variants_id_product_uq UNIQUE (id, product_id)
);
CREATE TABLE sources (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), brand_id uuid REFERENCES brands(id) ON DELETE RESTRICT, name varchar(255) NOT NULL,
    slug varchar(255) NOT NULL UNIQUE, source_type source_type NOT NULL, base_url text NOT NULL, is_active boolean NOT NULL DEFAULT true,
    crawl_interval_minutes integer NOT NULL DEFAULT 1440 CHECK (crawl_interval_minutes > 0), created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE crawl_jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), source_id uuid NOT NULL REFERENCES sources(id) ON DELETE RESTRICT, job_type crawl_job_type NOT NULL,
    status crawl_job_status NOT NULL DEFAULT 'queued', requested_by varchar(100), started_at timestamptz, finished_at timestamptz,
    discovered_count integer NOT NULL DEFAULT 0 CHECK (discovered_count >= 0), success_count integer NOT NULL DEFAULT 0 CHECK (success_count >= 0),
    warning_count integer NOT NULL DEFAULT 0 CHECK (warning_count >= 0), failed_count integer NOT NULL DEFAULT 0 CHECK (failed_count >= 0), metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(), CONSTRAINT crawl_jobs_time_ck CHECK (finished_at IS NULL OR started_at IS NULL OR finished_at >= started_at)
);
CREATE TABLE source_records (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), source_id uuid NOT NULL REFERENCES sources(id) ON DELETE RESTRICT, product_id uuid REFERENCES products(id) ON DELETE RESTRICT,
    variant_id uuid REFERENCES product_variants(id) ON DELETE RESTRICT, crawl_job_id uuid REFERENCES crawl_jobs(id) ON DELETE SET NULL, source_url text NOT NULL,
    source_product_id varchar(255), raw_title text, raw_payload jsonb NOT NULL DEFAULT '{}'::jsonb, page_hash varchar(64), parse_status parse_status NOT NULL DEFAULT 'pending',
    quality_score numeric(3,2) CHECK (quality_score IS NULL OR quality_score BETWEEN 0 AND 1), error_message text, crawled_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE offers (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), variant_id uuid NOT NULL REFERENCES product_variants(id) ON DELETE RESTRICT, source_id uuid NOT NULL REFERENCES sources(id) ON DELETE RESTRICT,
    source_url text NOT NULL, source_product_id varchar(255), currency char(3) NOT NULL DEFAULT 'CNY' CHECK (currency = upper(currency) AND currency ~ '^[A-Z]{3}$'),
    list_price numeric(12,2) NOT NULL CHECK (list_price >= 0), sale_price numeric(12,2) CHECK (sale_price IS NULL OR sale_price >= 0), availability offer_availability NOT NULL DEFAULT 'unknown',
    last_crawled_at timestamptz NOT NULL DEFAULT now(), last_changed_at timestamptz NOT NULL DEFAULT now(), is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(), CONSTRAINT offers_variant_source_uq UNIQUE (variant_id, source_id)
);
CREATE TABLE product_images (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), product_id uuid NOT NULL REFERENCES products(id) ON DELETE RESTRICT, variant_id uuid,
    source_id uuid NOT NULL REFERENCES sources(id) ON DELETE RESTRICT, url text NOT NULL, alt_text text, sort_order smallint NOT NULL DEFAULT 0 CHECK (sort_order >= 0), is_primary boolean NOT NULL DEFAULT false, created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE product_images ADD CONSTRAINT product_images_variant_product_fk FOREIGN KEY (variant_id, product_id) REFERENCES product_variants(id, product_id) ON DELETE RESTRICT;
CREATE TABLE crawl_logs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, crawl_job_id uuid NOT NULL REFERENCES crawl_jobs(id) ON DELETE CASCADE, level varchar(20) NOT NULL, message text NOT NULL, context jsonb NOT NULL DEFAULT '{}'::jsonb, created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX products_listing_idx ON products (status, updated_at DESC);
CREATE INDEX products_filter_idx ON products (brand_id, category, status);
CREATE INDEX variants_product_idx ON product_variants (product_id);
CREATE INDEX variants_filter_idx ON product_variants (cpu_brand, cpu_series, gpu_brand, gpu_model, memory_gb, storage_gb);
CREATE INDEX offers_active_price_idx ON offers (sale_price) WHERE is_active;
CREATE INDEX offers_source_active_idx ON offers (source_id, is_active);
CREATE UNIQUE INDEX offers_source_product_uq ON offers (source_id, source_product_id) WHERE source_product_id IS NOT NULL;
CREATE INDEX records_source_crawled_idx ON source_records (source_id, crawled_at DESC);
CREATE INDEX records_job_idx ON source_records (crawl_job_id);
CREATE INDEX records_status_idx ON source_records (parse_status);
CREATE INDEX products_search_idx ON products USING gin (to_tsvector('simple', coalesce(name,'') || ' ' || coalesce(model_number,'')));
CREATE TRIGGER brands_updated_at BEFORE UPDATE ON brands FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER products_updated_at BEFORE UPDATE ON products FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER variants_updated_at BEFORE UPDATE ON product_variants FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER sources_updated_at BEFORE UPDATE ON sources FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER jobs_updated_at BEFORE UPDATE ON crawl_jobs FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER offers_updated_at BEFORE UPDATE ON offers FOR EACH ROW EXECUTE FUNCTION set_updated_at();
'''


def upgrade() -> None:
    op.execute(UP)


def downgrade() -> None:
    op.execute("DROP TABLE crawl_logs, product_images, offers, source_records, crawl_jobs, sources, product_variants, products, brands CASCADE; DROP FUNCTION set_updated_at(); DROP TYPE crawl_job_status, crawl_job_type, parse_status, source_type, offer_availability, product_status, product_category;")
