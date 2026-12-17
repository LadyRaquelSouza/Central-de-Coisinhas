"""Versioned, descriptive snapshot; not a credential or approval."""
from dataclasses import dataclass, fields
from datetime import date
from hashlib import sha256
import json
from .contract_review_report import build_report, IntegratedReport, Evidence
from .contract_review_assistant import CandidateReport
from .contract_review_diff import Comparison, Change
from .contract_signature import Anchor
from .contract_trust import Artifact
from .contracts import Protection, AdditionalDependency
from .core import Resource

DOMAIN = b"central-de-coisinhas/review-snapshot/v1\x00"
EVALUATOR = "review-e3.4d2-v1"
MAX_SNAPSHOT_BYTES = 8 * 1024 * 1024

# Explicit schema allowlist; fail closed on model field drift.
MODELS = {
    Artifact: ("contract_id", "revision", "schema_version", "sha256"),
    CandidateReport: ("artifact", "manifest_sha256", "manifest_matches",
                      "signature_valid", "issues"),
    IntegratedReport: ("assessment", "comparison", "evidence", "issues"),
    Comparison: ("baseline", "candidate", "changes", "issues"),
    Change: ("field", "kind", "before", "after"),
    Evidence: ("candidate", "source", "claim", "content_sha256"),
    Protection: ("resource", "reason"),
    AdditionalDependency: ("dependent", "required", "reason"),
}


def project(value):
    if value is None or type(value) in (str, bool, int):
        return value
    if type(value) is date:
        return value.isoformat()
    if type(value) is tuple:
        return [project(x) for x in value]
    if type(value) is Resource:
        if {f.name for f in fields(Resource)} != {"adapter", "scope", "identifier"}:
            raise ValueError("Resource schema drift")
        return {"adapter": value.adapter, "scope": value.scope.value,
                "identifier": value.identifier}
    names = MODELS.get(type(value))
    if names is None or set(names) != {f.name for f in fields(value)}:
        raise ValueError("Unsupported projection or schema drift")
    return {name: project(getattr(value, name)) for name in names}


def optional_digest(raw):
    if raw is None:
        return None
    if type(raw) is not bytes:
        raise ValueError("Expected exact bytes")
    return sha256(raw).hexdigest()


@dataclass(frozen=True)
class Snapshot:
    canonical: bytes
    sha256: str

    @property
    def safe_for_mutation(self):
        return False


def snapshot(raw, *, today, baseline_raw=None, evidence=(),
             manifest_raw=None, signature=None, anchors=()):
    if type(anchors) is not tuple or any(type(a) is not Anchor for a in anchors):
        raise ValueError("Invalid anchors")
    if {f.name for f in fields(Anchor)} != {"signer_id", "public_key", "contract_ids"}:
        raise ValueError("Anchor schema drift")
    signature_digest = optional_digest(signature)
    report = build_report(raw, today=today, baseline_raw=baseline_raw,
                          evidence=evidence, manifest_raw=manifest_raw,
                          signature=signature, anchors=anchors)
    data = {
        "schema": 1, "evaluator": EVALUATOR, "reference_date": today.isoformat(),
        "signature_sha256": signature_digest,
        "anchors": [{"signer_id": a.signer_id,
                     "public_key_sha256": optional_digest(a.public_key),
                     "contract_ids": list(a.contract_ids)} for a in anchors],
        "report": project(report), "safe_for_mutation": False,
    }
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(canonical) > MAX_SNAPSHOT_BYTES:
        raise ValueError("Snapshot too large")
    return Snapshot(canonical, sha256(DOMAIN + canonical).hexdigest())
