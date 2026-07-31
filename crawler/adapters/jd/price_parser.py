from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from .models import JdPrice


def _decimal(value: str | None) -> Decimal | None:
    if not value:
        return None
    match = re.search(r"\d+(?:\.\d{1,2})?", value.replace(",", ""))
    if not match:
        return None
    try:
        return Decimal(match.group(0)).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def parse_prices(fields: dict[str, str]) -> JdPrice:
    return JdPrice(
        display_price=_decimal(fields.get("display-price")),
        list_price=_decimal(fields.get("list-price")),
        coupon_price=_decimal(fields.get("coupon-price")),
        installment_price=_decimal(fields.get("installment-price")),
    )

