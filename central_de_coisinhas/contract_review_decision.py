"""In-memory editorial decisions; correspondence is not authentication."""
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json
from .contract_review_snapshot import snapshot, Snapshot
from .contract_trust import digest

DOMAIN = b"central-de-coisinhas/editorial-record/v1\x00"


@dataclass(frozen=True)
class EditorialRecord:
    schema: int
    snapshot_sha256: str
    decision: str
    reviewer: str
    decided_on: date
    justification: str
    sha256: str

    @property
    def authenticated(self):
        return False

    @property
    def safe_for_mutation(self):
        return False


def _text(value, limit):
    if (type(value) is not str or not 1 <= len(value) <= limit
            or not value.strip() or not value.isprintable()):
        raise ValueError("Invalid editorial text")
    return value


def _record(snapshot_digest, decision, reviewer, decided_on, justification):
    digest(snapshot_digest)
    if type(decision) is not str or decision not in ("reject", "defer"):
        raise ValueError("Decision unavailable")
    if type(decided_on) is not date:
        raise ValueError("Invalid declared decision date")
    _text(reviewer, 128)
    _text(justification, 2048)
    payload = {"schema": 1, "snapshot_sha256": snapshot_digest,
               "decision": decision, "reviewer": reviewer,
               "decided_on": decided_on.isoformat(), "justification": justification}
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":")).encode("utf-8")
    return EditorialRecord(1, snapshot_digest, decision, reviewer, decided_on,
                           justification, sha256(DOMAIN + canonical).hexdigest())


def confirm(raw, *, reviewed: Snapshot, decision, reviewer, decided_on,
            justification, today, baseline_raw=None, evidence=(),
            manifest_raw=None, signature=None, anchors=()):
    """Require explicit decision and exact recomputation of displayed snapshot."""
    current = snapshot(raw, today=today, baseline_raw=baseline_raw,
                       evidence=evidence, manifest_raw=manifest_raw,
                       signature=signature, anchors=anchors)
    if type(reviewed) is not Snapshot or reviewed != current:
        raise ValueError("Reviewed snapshot no longer matches")
    return _record(current.sha256, decision, reviewer, decided_on, justification)


def corresponds(record, raw, *, today, baseline_raw=None, evidence=(),
                manifest_raw=None, signature=None, anchors=()):
    """Check content correspondence only; a forged record can also correspond."""
    if type(record) is not EditorialRecord or type(record.schema) is not int or record.schema != 1:
        return False
    try:
        expected = _record(record.snapshot_sha256, record.decision, record.reviewer,
                           record.decided_on, record.justification)
        if expected != record:
            return False
        current = snapshot(raw, today=today, baseline_raw=baseline_raw,
                           evidence=evidence, manifest_raw=manifest_raw,
                           signature=signature, anchors=anchors)
    except ValueError:
        return False
    return current.sha256 == record.snapshot_sha256
