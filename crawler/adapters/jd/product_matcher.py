from __future__ import annotations

import re

from ..jd_brand_rules import get_rule
from .models import ExistingVariant, JdProductPage, MatchResult, MatchStatus


def _same(left: str | None, right: str | None) -> bool:
    if not left or not right:
        return False
    return re.sub(r"\s+", "", left).lower() == re.sub(r"\s+", "", right).lower()


def _brand_matches(product: JdProductPage, variant: ExistingVariant) -> bool:
    rule = get_rule(variant.brand)
    title = product.title.lower()
    return any(alias.lower() in title for alias in rule.PRODUCT_ALIASES)


def match_product(product: JdProductPage, variants: list[ExistingVariant]) -> MatchResult:
    compatible = [variant for variant in variants if _brand_matches(product, variant)]
    model = product.spec_text.get("model-number")
    exact_model = [variant for variant in compatible if _same(model, variant.model_number)]
    if len(exact_model) == 1:
        variant = exact_model[0]
        return MatchResult(MatchStatus.MATCHED, variant.product_id, variant.variant_id, "exact_model_number", 1.0)
    source_sku = product.spec_text.get("source-sku")
    exact_sku = [variant for variant in compatible if _same(source_sku, variant.source_sku)]
    if len(exact_sku) == 1:
        variant = exact_sku[0]
        return MatchResult(MatchStatus.MATCHED, variant.product_id, variant.variant_id, "brand_source_sku", 0.98)
    config_keys = ("cpu", "memory", "storage", "screen")
    exact_config = [
        variant
        for variant in compatible
        if all(_same(product.spec_text.get(key), getattr(variant, key)) for key in config_keys)
    ]
    if len(exact_config) == 1:
        variant = exact_config[0]
        return MatchResult(MatchStatus.MATCHED, variant.product_id, variant.variant_id, "exact_configuration", 0.95)
    if compatible:
        return MatchResult(MatchStatus.CANDIDATE, confidence_score=0.5)
    return MatchResult(MatchStatus.UNMATCHED)

