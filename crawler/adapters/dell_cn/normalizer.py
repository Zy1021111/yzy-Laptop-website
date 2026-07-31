from ..common import normalize_fields
from .manifest import MANIFEST


def normalize(raw: dict):
    return normalize_fields(raw, MANIFEST)

