"""Independent fingerprint comparison for descriptive anchor review."""
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from .contracts import token
from .contract_signature import Anchor, MAX_ANCHORS


@dataclass(frozen=True)
class AnchorReference:
    """Expected fingerprint and exact scope, obtained outside the bundle."""
    signer_id: str
    key_sha256: str
    contract_ids: tuple[str, ...]
    reviewed_on: date

    def __post_init__(self):
        token(self.signer_id)
        if (not isinstance(self.key_sha256, str) or len(self.key_sha256) != 64
                or any(c not in "0123456789abcdef" for c in self.key_sha256)):
            raise ValueError("Invalid fingerprint")
        if (not isinstance(self.contract_ids, tuple) or not 1 <= len(self.contract_ids) <= 64):
            raise ValueError("Invalid reference scope")
        for item in self.contract_ids:
            token(item)
        if len(set(self.contract_ids)) != len(self.contract_ids) or type(self.reviewed_on) is not date:
            raise ValueError("Invalid reference")


@dataclass(frozen=True)
class AnchorReview:
    matches: bool
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(anchors, references, *, today):
    """Compare supplied sets; neither the references nor reviewer are authenticated."""
    if type(today) is not date:
        raise ValueError("Invalid reference date")
    for values, cls in ((anchors, Anchor), (references, AnchorReference)):
        if (not isinstance(values, tuple) or len(values) > MAX_ANCHORS
                or any(not isinstance(a, cls) for a in values)
                or len({a.signer_id for a in values}) != len(values)):
            raise ValueError("Invalid anchor review set")
    if (len({a.public_key for a in anchors}) != len(anchors)
            or len({r.key_sha256 for r in references}) != len(references)):
        raise ValueError("Duplicate key")
    issues = ["anchor-provenance-unverified", "reviewer-authentication-unavailable",
              "trusted-time-unavailable", "operational-trust-unestablished"]
    mismatches = []
    by_id = {r.signer_id: r for r in references}
    if not anchors or not references:
        mismatches.append("anchor-reference-unavailable")
    if set(by_id) != {a.signer_id for a in anchors}:
        mismatches.append("anchor-reference-set-mismatch")
    for anchor in anchors:
        reference = by_id.get(anchor.signer_id)
        if reference is None:
            continue
        if sha256(anchor.public_key).hexdigest() != reference.key_sha256:
            mismatches.append("anchor-fingerprint-mismatch")
        if set(anchor.contract_ids) != set(reference.contract_ids):
            mismatches.append("anchor-scope-mismatch")
        if reference.reviewed_on > today:
            mismatches.append("anchor-reference-date-future")
    return AnchorReview(not mismatches, tuple(dict.fromkeys(issues + mismatches)))
