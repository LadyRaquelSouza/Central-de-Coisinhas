"""Descriptive integrated review; evidence is supplied data, not verified fact."""
from dataclasses import dataclass
from hashlib import sha256
from .contract_review_assistant import assess, CandidateReport
from .contract_review_diff import compare, Comparison
from .contract_trust import Artifact
from .contracts import reference

MAX_EVIDENCE = 64
MAX_EVIDENCE_BYTES = 65536


@dataclass(frozen=True)
class Evidence:
    candidate: Artifact
    source: str
    claim: str
    content_sha256: str

    @property
    def authenticated(self):
        return False


@dataclass(frozen=True)
class IntegratedReport:
    assessment: CandidateReport
    comparison: Comparison | None
    evidence: tuple[Evidence, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def build_report(raw, *, today, baseline_raw=None, evidence=(),
                 manifest_raw=None, signature=None, anchors=()):
    """Evidence entries are (HTTPS source, declared claim, exact supplied bytes).
    No retrieval, execution, persistence, or verification of evidence claims.
    """
    assessment = assess(raw, today=today, manifest_raw=manifest_raw,
                        signature=signature, anchors=anchors)
    comparison = None
    issues = list(assessment.issues)
    if baseline_raw is not None:
        if type(baseline_raw) is not bytes:
            raise ValueError("Invalid baseline bytes")
        comparison = compare(baseline_raw, raw)
        if comparison.candidate != assessment.artifact:
            raise ValueError("Candidate binding mismatch")
        issues.remove("baseline-not-reviewed")
        issues.extend(comparison.issues)
    if type(evidence) is not tuple or len(evidence) > MAX_EVIDENCE:
        raise ValueError("Invalid evidence collection")
    records = []
    seen = set()
    for entry in evidence:
        if type(entry) is not tuple or len(entry) != 3:
            raise ValueError("Invalid evidence entry")
        source, claim, content = entry
        reference(source)
        if (type(claim) is not str or not 1 <= len(claim) <= 512
                or not claim.strip() or not claim.isprintable()):
            raise ValueError("Invalid evidence claim")
        if type(content) is not bytes or not 1 <= len(content) <= MAX_EVIDENCE_BYTES:
            raise ValueError("Invalid evidence bytes")
        record = Evidence(assessment.artifact, source, claim,
                          sha256(content).hexdigest())
        if record in seen:
            raise ValueError("Duplicate evidence")
        seen.add(record)
        records.append(record)
    if records:
        issues.append("evidence-claims-unverified")
        issues.append("evidence-conflicts-not-assessed")
    else:
        issues.append("evidence-unavailable")
    return IntegratedReport(assessment, comparison, tuple(records),
                            tuple(dict.fromkeys(issues)))
