"""Pure trust metadata and exact artifact binding; no signature verification yet."""
from dataclasses import dataclass
from datetime import date
import re
from .contracts import token, revision_number
from .contract_store import inspect

HEX = re.compile(r"[0-9a-f]{64}")


def digest(value):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError("Invalid SHA-256 digest")
    return value


@dataclass(frozen=True)
class Artifact:
    contract_id: str
    revision: int
    schema_version: int
    sha256: str

    def __post_init__(self):
        token(self.contract_id)
        revision_number(self.revision)
        if type(self.schema_version) is not int or self.schema_version not in (2, 3):
            raise ValueError("Unsupported trust schema")
        digest(self.sha256)


@dataclass(frozen=True)
class ReviewRecord:
    artifact: Artifact
    reviewed_on: date

    def __post_init__(self):
        if not isinstance(self.artifact, Artifact) or type(self.reviewed_on) is not date:
            raise ValueError("Invalid review record")


@dataclass(frozen=True)
class TrustReview:
    artifact: Artifact
    integrity_matches: bool
    review_matches: bool
    issues: tuple[str, ...]

    @property
    def authenticated(self):
        return False

    @property
    def safe_for_mutation(self):
        return False


def identify(raw: bytes) -> Artifact:
    inspected = inspect(raw)
    c = inspected.contract
    return Artifact(c.contract_id, c.revision, c.schema_version, inspected.digest)


def review(raw: bytes, expected: Artifact, record: ReviewRecord | None = None,
           *, today: date) -> TrustReview:
    """Compare exact bytes and review metadata, not signer identity or authority."""
    if not isinstance(expected, Artifact) or type(today) is not date:
        raise ValueError("Invalid trust input")
    if record is not None and not isinstance(record, ReviewRecord):
        raise ValueError("Invalid review record")
    actual = identify(raw)
    issues = []
    matches = actual == expected
    if not matches:
        issues.append("artifact-mismatch")
    reviewed = record is not None and record.artifact == actual and matches
    if not reviewed:
        issues.append("review-binding-unavailable")
    if record is not None and record.reviewed_on > today:
        reviewed = False
        issues.append("review-date-future")
    issues.extend(("expected-digest-untrusted", "signature-verification-unavailable",
                   "reviewer-authentication-unavailable", "selection-unverified",
                   "operational-trust-unestablished"))
    return TrustReview(actual, matches, reviewed, tuple(issues))
