from ..base import SourceManifest

MANIFEST = SourceManifest(
    source_id="hp-cn-official",
    brand="HP",
    source_type="official_website",
    allowed_domains=("hp.com", "hp.com.cn"),
    max_requests_per_minute=20,
    parser_version="hp-1",
)

