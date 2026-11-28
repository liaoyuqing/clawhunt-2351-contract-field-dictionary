"""Deterministic validators for the contract field dictionary rules."""

from __future__ import annotations

import re
from datetime import date
from typing import Any, Iterable

# GB 32100-2015: 31 characters, I O S V Z excluded
USCC_CHARSET = "0123456789ABCDEFGHJKLMNPQRTUWXY"
USCC_WEIGHTS = [1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28]

TAX_RATES = (0.0, 0.03, 0.06, 0.09, 0.13)
CONTRACT_TYPES = ("membership", "lease", "membership_lease")
ENTRY_MODES = ("esign_callback", "scan_ocr_review", "manual")
CONTRACT_NO_RE = re.compile(r"^HT-[0-9]{4}-(MB|LE|ML)-[0-9]{6}$")

# AC2: four e-sign states with an explicit whitelist of 4 allowed transitions.
# Everything else, including 2 explicitly forbidden reverse flows, is rejected.
ALLOWED_ESIGN_TRANSITIONS = {
    ("not_initiated", "signing"),
    ("signing", "signed"),
    ("signing", "revoked"),
    ("not_initiated", "revoked"),
}
FORBIDDEN_ESIGN_TRANSITIONS = {
    ("signed", "signing"),
    ("revoked", "signing"),
}


class RuleViolation(ValueError):
    """Raised when a value breaks a dictionary rule."""

    def __init__(self, rule_id: str, message: str) -> None:
        super().__init__(f"{rule_id}: {message}")
        self.rule_id = rule_id
        self.message = message


def uscc_check_char(first17: str) -> str:
    """Return the expected 18th character for a 17-character prefix."""
    if len(first17) != 17:
        raise RuleViolation("USCC-01", "prefix must be 17 characters")
    total = 0
    for idx, ch in enumerate(first17):
        pos = USCC_CHARSET.find(ch)
        if pos < 0:
            raise RuleViolation("USCC-01", f"illegal character at position {idx + 1}")
        total += pos * USCC_WEIGHTS[idx]
    return USCC_CHARSET[(31 - total % 31) % 31]


def validate_uscc(code: str) -> str:
    """Validate an 18-character unified social credit code (AC: party identity)."""
    if len(code) != 18:
        raise RuleViolation("USCC-01", "length must be 18")
    upper = code.upper()
    for idx, ch in enumerate(upper):
        if USCC_CHARSET.find(ch) < 0:
            raise RuleViolation("USCC-01", f"illegal character at position {idx + 1}")
    if uscc_check_char(upper[:17]) != upper[17]:
        raise RuleViolation("USCC-01", "check code mismatch")
    return upper


def validate_contract_no(value: str) -> str:
    if not CONTRACT_NO_RE.match(value):
        raise RuleViolation("NO-01", "format must be HT-YYYY-XX-NNNNNN")
    return value


def validate_amounts(inclusive_cents: int, rate: float) -> int:
    """Return the expected tax-exclusive amount in cents for a given rate."""
    if inclusive_cents < 0:
        raise RuleViolation("AMT-01", "inclusive amount must not be negative")
    if rate not in TAX_RATES:
        raise RuleViolation("AMT-01", "tax rate not in the allowed set")
    return int(round(inclusive_cents / (1.0 + rate)))


def check_amount_triplet(inclusive_cents: int, exclusive_cents: int, tax_cents: int, rate: float) -> None:
    expected_exclusive = validate_amounts(inclusive_cents, rate)
    if abs(exclusive_cents - expected_exclusive) > 1:
        raise RuleViolation("AMT-01", "exclusive amount mismatch beyond 1 cent")
    if tax_cents != inclusive_cents - exclusive_cents:
        raise RuleViolation("AMT-01", "tax amount must equal inclusive minus exclusive")


def check_payment_nodes(nodes: Iterable[dict[str, Any]], total_cents: int) -> None:
    items = list(nodes)
    if not 1 <= len(items) <= 12:
        raise RuleViolation("PAY-01", "node count must be 1..12")
    if sum(int(n["ratio_bp"]) for n in items) != 10000:
        raise RuleViolation("PAY-01", "ratio_bp total must be 10000")
    if sum(int(n["amount_cents"]) for n in items) != total_cents:
        raise RuleViolation("PAY-01", "amount_cents total must equal inclusive amount")


def check_object_key(key: str) -> str:
    """Reject public URLs: only a bare object key is allowed (AC3)."""
    if key.startswith("http://") or key.startswith("https://"):
        raise RuleViolation("OBJ-01", "object key must not be a URL")
    if "?" in key or "#" in key:
        raise RuleViolation("OBJ-01", "object key must not carry query or fragment")
    if not key.startswith("contracts/"):
        raise RuleViolation("OBJ-01", "object key must start with contracts/")
    return key


def check_service_period(start: date, end: date) -> None:
    if end <= start:
        raise RuleViolation("DATE-01", "end date must be after start date")
    if (end - start).days > 3650:
        raise RuleViolation("DATE-01", "service period must not exceed 10 years")


def check_contract_type(contract_type: str, site_id: str | None) -> None:
    if contract_type not in CONTRACT_TYPES:
        raise RuleViolation("TYPE-01", "unknown contract type")
    if contract_type in ("lease", "membership_lease") and not site_id:
        raise RuleViolation("TYPE-01", "lease contracts require site_id")


def check_esign_transition(current: str, target: str) -> None:
    """Only the 4 whitelisted e-sign transitions are allowed (ESIGN-01)."""
    if (current, target) not in ALLOWED_ESIGN_TRANSITIONS:
        raise RuleViolation(
            "ESIGN-01",
            f"transition {current} -> {target} is not allowed; see ESIGN_TRANSITIONS",
        )


def check_entry_mode(mode: str, source_ref: str | None) -> None:
    if mode not in ENTRY_MODES:
        raise RuleViolation("ENTRY-01", "unknown entry mode")
    if mode != "manual" and not source_ref:
        raise RuleViolation("ENTRY-02", "non-manual entry requires a source reference")
