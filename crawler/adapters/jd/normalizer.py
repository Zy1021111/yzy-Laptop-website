from .models import JdOffer, JdProductPage, MatchResult, MatchStatus


def normalize_offer(product: JdProductPage, match: MatchResult) -> JdOffer:
    return JdOffer(
        platform="jd",
        store_id=product.store_id,
        store_name=product.store_name,
        product_id=product.product_id,
        sku_id=product.sku_id,
        source_url=product.product_url,
        sale_price=product.price.display_price,
        availability=product.availability,
        match_status=match.status,
        variant_id=match.variant_id,
        observed_at=product.observed_at,
        is_active=match.status is MatchStatus.MATCHED and product.price.display_price is not None,
    )

