"""Explicit review of exact signed bundles; import is not activation."""
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from .contract_manifest import decode
from .contract_signature import verify
from .contract_trust import Artifact, digest
from .contracts import token


@dataclass(frozen=True)
class BundleReview:
    artifact: Artifact
    manifest_sha256: str
    signature_sha256: str
    key_sha256: str
    signer_id: str
    reviewed_on: date

    def __post_init__(self):
        if not isinstance(self.artifact, Artifact) or type(self.reviewed_on) is not date:
            raise ValueError("Invalid review")
        for value in (self.manifest_sha256, self.signature_sha256, self.key_sha256):
            digest(value)
        token(self.signer_id)

    @property
    def safe_for_mutation(self):
        return False


def prepare(contract_raw, manifest_raw, signature, anchors, *, today):
    """Require mathematical verification and exact binding, relative to anchors."""
    verification = verify(contract_raw, manifest_raw, signature, anchors, today=today)
    if (not verification.signature_valid or not verification.artifact_matches
            or "issuance-date-future" in verification.issues):
        raise ValueError("Signed bundle did not pass verification")
    manifest = decode(manifest_raw)
    anchor = next(a for a in anchors if a.signer_id == manifest.signer_id)
    return BundleReview(manifest.artifact, sha256(manifest_raw).hexdigest(),
                        sha256(signature).hexdigest(), sha256(anchor.public_key).hexdigest(),
                        manifest.signer_id, today)


def confirm(contract_raw, manifest_raw, signature, anchors, reviewed, *,
            today, confirmed=False):
    """Recompute all bindings; caller confirmation is not authenticated identity."""
    if confirmed is not True or not isinstance(reviewed, BundleReview):
        raise ValueError("Explicit bundle review and confirmation required")
    current = prepare(contract_raw, manifest_raw, signature, anchors, today=today)
    if current != reviewed:
        raise ValueError("Bundle or review date changed; review again")
    return current
