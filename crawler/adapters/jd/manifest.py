from ..base import SourceManifest

JD_MANIFEST = SourceManifest(
    source_id="jd-public-catalog",
    brand="JD",
    source_type="official_store",
    allowed_domains=("jd.com",),
    crawl_interval_minutes=360,
    max_requests_per_minute=12,
    max_concurrent_requests=1,
    parser_version="jd-1",
)

