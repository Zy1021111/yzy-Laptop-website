from __future__ import annotations

from dataclasses import dataclass

from ..html import extract_fields
from ..jd_brand_rules import get_rule
from .models import JdStore, VerificationStatus


@dataclass(frozen=True)
class StoreValidationResult:
    status: VerificationStatus
    reasons: tuple[str, ...]


def validate_store(store: JdStore, html: str) -> StoreValidationResult:
    rule = get_rule(store.brand)
    fields = extract_fields(html)
    reasons: list[str] = []
    if store.store_id not in rule.OFFICIAL_STORE_IDS:
        reasons.append("store id is not in the official whitelist")
    if fields.get("store-id") != store.store_id:
        reasons.append("page store id does not match registered store")
    page_name = fields.get("store-name", "")
    if page_name not in rule.STORE_NAME_ALIASES or store.store_name not in rule.STORE_NAME_ALIASES:
        reasons.append("store name is not an approved official name")
    if fields.get("official-badge", "").lower() != "official":
        reasons.append("official identity badge is missing")
    if fields.get("public-access", "").lower() != "allowed":
        reasons.append("public page access is not confirmed")
    if fields.get("robots-allowed", "").lower() != "allowed":
        reasons.append("robots access is not confirmed")
    if fields.get("login-required", "").lower() != "no":
        reasons.append("login is required")
    if fields.get("captcha", "").lower() != "no":
        reasons.append("captcha is present")
    if fields.get("terms-allowed", "").lower() != "allowed":
        reasons.append("terms do not allow public collection")
    if not store.verification_evidence:
        reasons.append("verification evidence is missing")
    status = VerificationStatus.VERIFIED if not reasons else VerificationStatus.REJECTED
    return StoreValidationResult(status, tuple(reasons))
