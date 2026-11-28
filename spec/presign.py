"""Object-storage access for contract originals: path-only storage + short-lived presigned reads."""

from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Callable

DEFAULT_TTL_SECONDS = 300
MAX_TTL_SECONDS = 900


@dataclass(frozen=True)
class PresignedLink:
    """An ephemeral read link. It is returned to the caller and never persisted."""

    key: str
    expires_at: int
    signature: str
    ttl_seconds: int

    def as_query(self) -> dict[str, str]:
        return {"key": self.key, "exp": str(self.expires_at), "sig": self.signature}


def build_object_key(org_id: str, year: int, contract_no: str, sha256_hex: str) -> str:
    """Deterministic key layout: contracts/{org}/{year}/{contract_no}/{sha16}.pdf."""
    if len(sha256_hex) != 64:
        raise ValueError("sha256 must be 64 hex chars")
    return f"contracts/{org_id}/{year}/{contract_no}/{sha256_hex[:16]}.pdf"


class Signer:
    """HMAC-SHA256 signer. The secret comes from the environment, never from source."""

    def __init__(self, secret: bytes, bucket: str, clock: Callable[[], float] = time.time) -> None:
        if len(secret) < 16:
            raise ValueError("signing secret too short")
        self._secret = secret
        self._bucket = bucket
        self._clock = clock

    def _sign(self, key: str, expires_at: int) -> str:
        payload = f"{self._bucket}\n{key}\n{expires_at}".encode("utf-8")
        return hmac.new(self._secret, payload, hashlib.sha256).hexdigest()

    def presign(self, key: str, ttl_seconds: int = DEFAULT_TTL_SECONDS) -> PresignedLink:
        if key.startswith("http://") or key.startswith("https://"):
            raise ValueError("presign expects an object key, not a URL")
        if not 1 <= ttl_seconds <= MAX_TTL_SECONDS:
            raise ValueError("ttl must be between 1 and 900 seconds")
        expires_at = int(self._clock()) + ttl_seconds
        return PresignedLink(key=key, expires_at=expires_at, signature=self._sign(key, expires_at), ttl_seconds=ttl_seconds)

    def verify(self, link: PresignedLink) -> bool:
        """Signature must match and the link must not be expired."""
        if not hmac.compare_digest(self._sign(link.key, link.expires_at), link.signature):
            return False
        return int(self._clock()) < link.expires_at


def redact_key(key: str) -> str:
    """Log-safe rendering: keep the tail hash prefix, drop the tenant segment."""
    parts = key.split("/")
    if len(parts) < 5:
        return "contracts/<redacted>"
    return f"contracts/<org>/{parts[2]}/{parts[3]}/{parts[4]}"
