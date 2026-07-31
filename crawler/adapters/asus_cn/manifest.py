from ..base import SourceManifest

MANIFEST = SourceManifest(
    source_id="asus-cn-official",
    brand="ASUS",
    source_type="official_website",
    allowed_domains=("asus.com.cn",),
    max_requests_per_minute=20,
    parser_version="asus-1",
)

