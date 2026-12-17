"""Pure comparison against a supplied, unauthenticated baseline."""
from dataclasses import dataclass
from .contract_store import inspect
from .contract_trust import Artifact


@dataclass(frozen=True)
class Change:
    field: str
    kind: str
    before: object
    after: object


@dataclass(frozen=True)
class Comparison:
    baseline: Artifact
    candidate: Artifact
    changes: tuple[Change, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def compare(baseline_raw: bytes, candidate_raw: bytes) -> Comparison:
    """Compare every current Contract field; no authenticated baseline implied."""
    old, new = inspect(baseline_raw), inspect(candidate_raw)
    a, b = old.contract, new.contract
    baseline = Artifact(a.contract_id, a.revision, a.schema_version, old.digest)
    candidate = Artifact(b.contract_id, b.revision, b.schema_version, new.digest)
    if a.contract_id != b.contract_id or a.distribution_id != b.distribution_id:
        raise ValueError("Baseline identity mismatch")
    changes = []
    issues = ["baseline-provenance-unverified", "operational-trust-unestablished"]
    if b.revision < a.revision:
        issues.append("revision-regression")
    if b.revision == a.revision and old.digest != new.digest:
        issues.append("same-revision-bytes-changed")
    if b.schema_version < a.schema_version:
        issues.append("schema-regression")
    for field in ("schema_version", "revision", "reviewed_on"):
        before, after = getattr(a, field), getattr(b, field)
        if before != after:
            changes.append(Change(field, "changed", before, after))
    for field in ("versions", "variants", "builds", "capabilities",
                  "native_packages", "references", "provenance"):
        before, after = getattr(a, field), getattr(b, field)
        if before is None or after is None:
            if before != after:
                changes.append(Change(field, "changed", before, after))
                issues.append("scope-semantics-review-required")
            continue
        for item in before:
            if item not in after:
                changes.append(Change(field, "removed", item, None))
        for item in after:
            if item not in before:
                changes.append(Change(field, "added", None, item))
        if field in ("versions", "variants", "builds") and set(after) - set(before):
            issues.append("scope-expanded:" + field)
        if field == "capabilities" and set(before) - set(after):
            issues.append("capability-requirement-removed")
    for field, key in (("protections", lambda p: p.resource),
                       ("dependencies", lambda d: (d.dependent, d.required))):
        before = {key(x): x for x in getattr(a, field)}
        after = {key(x): x for x in getattr(b, field)}
        for identity, item in before.items():
            if identity not in after:
                changes.append(Change(field, "removed", item, None))
                issues.append(field + "-removed")
            elif item != after[identity]:
                changes.append(Change(field, "changed", item, after[identity]))
        for identity, item in after.items():
            if identity not in before:
                changes.append(Change(field, "added", None, item))
    return Comparison(baseline, candidate, tuple(changes),
                      tuple(dict.fromkeys(issues)))
