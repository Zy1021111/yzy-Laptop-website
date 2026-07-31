from ..base import SourceManifest

MANIFEST = SourceManifest(
    source_id="dell-cn-official",
    brand="Dell",
    source_type="official_website",
    allowed_domains=("dell.com",),
    max_requests_per_minute=15,
    parser_version="dell-1",
)

