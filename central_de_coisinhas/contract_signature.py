"""Verify detached Ed25519 signatures against independently supplied anchors."""
from dataclasses import dataclass
from datetime import date
from .contracts import token
from .contract_manifest import decode, signing_payload
from .contract_trust import identify

MAX_ANCHORS = 64


@dataclass(frozen=True)
class Anchor:
    signer_id: str
    public_key: bytes
    contract_ids: tuple[str, ...]

    def __post_init__(self):
        token(self.signer_id)
        if not isinstance(self.public_key, bytes) or len(self.public_key) != 32:
            raise ValueError("Invalid Ed25519 public key")
        if not isinstance(self.contract_ids, tuple) or not 1 <= len(self.contract_ids) <= 64:
            raise ValueError("Invalid anchor scope")
        for name in self.contract_ids:
            token(name)
        if len(set(self.contract_ids)) != len(self.contract_ids):
            raise ValueError("Duplicate anchor scope")


@dataclass(frozen=True)
class Verification:
    signature_valid: bool
    artifact_matches: bool
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def verify(contract_raw, manifest_raw, signature, anchors=(), *, today: date):
    """Verify relative to supplied anchors, not their provenance or trustworthiness."""
    if type(today) is not date:
        raise ValueError("Invalid reference date")
    if (not isinstance(anchors, tuple) or len(anchors) > MAX_ANCHORS
            or any(not isinstance(a, Anchor) for a in anchors)
            or len({a.signer_id for a in anchors}) != len(anchors)
            or len({a.public_key for a in anchors}) != len(anchors)):
        raise ValueError("Invalid or duplicate anchors")
    if not isinstance(signature, bytes) or len(signature) != 64:
        raise ValueError("Invalid signature length")
    manifest = decode(manifest_raw)
    matches = manifest.artifact == identify(contract_raw)
    issues = ["anchor-provenance-unverified", "review-and-selection-unverified",
              "operational-trust-unestablished"]
    if not matches:
        issues.append("artifact-mismatch")
    if manifest.issued_on > today:
        issues.append("issuance-date-future")
    anchor = next((a for a in anchors if a.signer_id == manifest.signer_id), None)
    valid = False
    if anchor is None:
        issues.append("signer-unknown")
    elif manifest.artifact.contract_id not in anchor.contract_ids:
        issues.append("signer-outside-scope")
    else:
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
        except ImportError:
            issues.append("crypto-backend-unavailable")
        else:
            try:
                Ed25519PublicKey.from_public_bytes(anchor.public_key).verify(
                    signature, signing_payload(manifest_raw))
            except InvalidSignature:
                issues.append("signature-invalid")
            except (ValueError, UnsupportedAlgorithm):
                issues.append("crypto-verification-unavailable")
            else:
                valid = True
    return Verification(valid, matches, tuple(issues))
