"""Descriptive key lifecycle policy; supplied records are not authenticated."""
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from .contract_signature import Anchor, MAX_ANCHORS
from .contracts import token


@dataclass(frozen=True)
class KeyValidity:
    signer_id: str
    key_sha256: str
    valid_from: date
    valid_until: date
    revoked: bool = False

    def __post_init__(self):
        token(self.signer_id)
        if (not isinstance(self.key_sha256, str) or len(self.key_sha256) != 64
                or any(c not in "0123456789abcdef" for c in self.key_sha256)):
            raise ValueError("Invalid fingerprint")
        if (type(self.valid_from) is not date or type(self.valid_until) is not date
                or self.valid_from >= self.valid_until or type(self.revoked) is not bool):
            raise ValueError("Invalid key validity")


@dataclass(frozen=True)
class LifecycleReview:
    eligible: bool
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(anchors, records, *, today):
    """Check exact key bindings and half-open dates; revocation is unconditional."""
    if type(today) is not date:
        raise ValueError("Invalid reference date")
    for values, cls in ((anchors, Anchor), (records, KeyValidity)):
        if (not isinstance(values, tuple) or len(values) > MAX_ANCHORS
                or any(not isinstance(v, cls) for v in values)
                or len({v.signer_id for v in values}) != len(values)):
            raise ValueError("Invalid lifecycle set")
    if (len({a.public_key for a in anchors}) != len(anchors)
            or len({r.key_sha256 for r in records}) != len(records)):
        raise ValueError("Duplicate lifecycle key")
    issues = ["key-lifecycle-provenance-unverified", "trusted-time-unavailable",
              "operational-trust-unestablished"]
    failures = []
    by_id = {r.signer_id: r for r in records}
    if not anchors or not records:
        failures.append("key-lifecycle-unavailable")
    if set(by_id) != {a.signer_id for a in anchors}:
        failures.append("key-lifecycle-set-mismatch")
    for anchor in anchors:
        record = by_id.get(anchor.signer_id)
        if record is None:
            continue
        if sha256(anchor.public_key).hexdigest() != record.key_sha256:
            failures.append("key-lifecycle-fingerprint-mismatch")
        if record.revoked:
            failures.append("key-revoked")
        if today < record.valid_from:
            failures.append("key-not-yet-valid")
        if today >= record.valid_until:
            failures.append("key-expired")
    return LifecycleReview(not failures, tuple(dict.fromkeys(issues + failures)))
