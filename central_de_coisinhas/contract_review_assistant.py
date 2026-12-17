"""Descriptive candidate review; no approval, persistence or operational trust."""
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from .contract_trust import Artifact, identify
from .contract_manifest import decode
from .contract_signature import verify
from .contracts import MAX_BYTES
from .contract_manifest import MAX_BYTES as MANIFEST_MAX


@dataclass(frozen=True)
class CandidateReport:
    artifact: Artifact
    manifest_sha256: str | None
    manifest_matches: bool | None
    signature_valid: bool | None
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def assess(raw: bytes, *, today: date, manifest_raw: bytes | None = None,
           signature: bytes | None = None, anchors=()) -> CandidateReport:
    """Reject malformed input; describe valid framing without granting trust."""
    if type(today) is not date:
        raise ValueError("Invalid reference date")
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_BYTES:
        raise ValueError("Invalid candidate size")
    artifact = identify(raw)
    issues = ["baseline-not-reviewed", "evidence-not-reviewed",
              "anchor-provenance-unverified", "review-and-selection-unverified",
              "reference-time-unverified", "operational-trust-unestablished"]
    manifest_digest = matches = valid = None
    if manifest_raw is None:
        if signature is not None or anchors != ():
            raise ValueError("Signature inputs require a manifest")
        issues.append("manifest-unavailable")
    else:
        if type(manifest_raw) is not bytes or not 1 <= len(manifest_raw) <= MANIFEST_MAX:
            raise ValueError("Invalid manifest size")
        manifest = decode(manifest_raw)
        manifest_digest = sha256(manifest_raw).hexdigest()
        matches = manifest.artifact == artifact
        if not matches:
            issues.append("artifact-mismatch")
        if manifest.issued_on > today:
            issues.append("issuance-date-future")
        if signature is not None:
            result = verify(raw, manifest_raw, signature, anchors, today=today)
            valid = result.signature_valid
            issues.extend(result.issues)
        elif anchors != ():
            raise ValueError("Anchors require a signature")
    if signature is None:
        issues.append("signature-unavailable")
    return CandidateReport(artifact, manifest_digest, matches, valid,
                           tuple(dict.fromkeys(issues)))
