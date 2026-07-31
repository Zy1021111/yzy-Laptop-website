from . import acer, asus, dell, hp, lenovo

RULES = {rule.BRAND: rule for rule in (lenovo, asus, hp, dell, acer)}


def get_rule(brand: str):
    try:
        return RULES[brand.strip().lower()]
    except KeyError as exc:
        raise ValueError(f"no JD brand rule registered for {brand}") from exc

