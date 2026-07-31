from ..common import discover_urls
from .manifest import MANIFEST


def discover(list_html: str, base_url: str) -> list[str]:
    return discover_urls(list_html, base_url, MANIFEST)

