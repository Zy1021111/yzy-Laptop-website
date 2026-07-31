from ..base import SourceManifest

MANIFEST = SourceManifest(
    source_id="acer-cn-official",
    brand="Acer",
    source_type="official_website",
    allowed_domains=("acer.com.cn",),
    max_requests_per_minute=20,
    parser_version="acer-1",
)

