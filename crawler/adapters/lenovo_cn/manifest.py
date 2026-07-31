from ..base import SourceManifest

MANIFEST = SourceManifest(
    source_id="lenovo-cn-official",
    brand="Lenovo",
    source_type="official_website",
    allowed_domains=("lenovo.com.cn",),
    max_requests_per_minute=20,
    parser_version="lenovo-1",
)

