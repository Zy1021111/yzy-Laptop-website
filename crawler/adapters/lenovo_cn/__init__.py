from .manifest import MANIFEST
from .parser import parse
from .discovery import discover
from .normalizer import normalize
from ..base import BaseAdapter, ProductObservation


class LenovoCnAdapter(BaseAdapter):
    manifest = MANIFEST

    def discover(self, list_html: str, base_url: str) -> list[str]:
        return discover(list_html, base_url)

    def parse(self, detail_html: str, source_url: str) -> dict:
        return parse(detail_html, source_url)

    def normalize(self, raw: dict) -> ProductObservation:
        return normalize(raw)

