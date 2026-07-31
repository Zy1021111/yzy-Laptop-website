from typing import Any

from ..common import parse_fields
from .manifest import MANIFEST
from .selectors import FIELD_SELECTORS


def parse(detail_html: str, source_url: str) -> dict[str, Any]:
    return parse_fields(detail_html, source_url, MANIFEST, FIELD_SELECTORS)

