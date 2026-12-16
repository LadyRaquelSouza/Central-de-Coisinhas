"""Consolidated read-only diagnostics; no operational trust credential."""
from dataclasses import dataclass
from datetime import date
from .contract_selection import SelectionStore
from .contract_layers import compose, Composition
from .context_review import review_context, MAX_REVIEW_AGE_DAYS
from .environment import Environment
from .anchor_provenance import review as review_anchors
from .key_lifecycle import review as review_lifecycle
from .key_history import bind_histories

BASELINE = ("anchor-provenance-unverified", "reviewer-authentication-unavailable",
            "history-rollback-resistance-unavailable", "trusted-time-unavailable",
            "reference-research-incomplete", "key-lifecycle-provenance-unverified",
            "operational-trust-unestablished")


@dataclass(frozen=True)
class TrustDiagnostic:
    selection_verified: bool
    composition: Composition | None
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def diagnose(store, anchors, environment, *, today, anchor_references=(), key_validity=(), key_histories=None):
    if (not isinstance(store, SelectionStore) or not isinstance(environment, Environment)
            or type(today) is not date):
        raise ValueError("Invalid trust diagnostic input")
    issues = list(BASELINE)
    try:
        anchor_review = review_anchors(anchors, anchor_references, today=today)
        issues.extend(anchor_review.issues)
        # References are optional for legacy descriptive verification; a supplied
        # mismatch must never be presented as successful selection verification.
        if anchor_references and not anchor_review.matches:
            return TrustDiagnostic(False, None, tuple(dict.fromkeys(issues)))
        lifecycle = review_lifecycle(anchors, key_validity, today=today)
        issues.extend(lifecycle.issues)
        if key_validity and not lifecycle.eligible:
            return TrustDiagnostic(False, None, tuple(dict.fromkeys(issues)))
        if key_histories is None:
            issues.append("key-history-unavailable")
        else:
            try:
                bind_histories(key_validity, key_histories)
            except ValueError:
                return TrustDiagnostic(False, None, (*dict.fromkeys(issues), "key-history-binding-failed"))
        history = store.load()
        if not history:
            return TrustDiagnostic(False, None, (*dict.fromkeys(issues), "selection-unavailable"))
        selected = history[-1]
        contracts = []
        for expected in selected.records:
            record, contract = store.bundles.load_verified(
                expected.artifact.contract_id, expected.artifact.revision, anchors, today=today)
            if record != expected:
                return TrustDiagnostic(False, None, (*dict.fromkeys(issues), "selection-binding-mismatch"))
            contracts.append(contract)
            if (today - record.reviewed_on).days > MAX_REVIEW_AGE_DAYS:
                issues.append(record.artifact.contract_id + ":local-review-expired")
        if store.load() != history:
            return TrustDiagnostic(False, None, (*dict.fromkeys(issues), "selection-changed"))
        composition = compose(contracts[0], contracts[1:], environment)
        issues.extend(review_context(environment, composition, today=today).issues)
    except (OSError, ValueError, UnicodeError, RecursionError):
        return TrustDiagnostic(False, None, (*dict.fromkeys(issues), "selection-verification-failed"))
    return TrustDiagnostic(True, composition, tuple(dict.fromkeys(issues)))


def planning_reasons(diagnostic, composition):
    """Caller diagnostics can add restrictions, never remove a baseline gate."""
    if diagnostic is None:
        return (*BASELINE, "trust-diagnostic-unavailable")
    if not isinstance(diagnostic, TrustDiagnostic):
        raise ValueError("Invalid trust diagnostic")
    reasons = [*BASELINE, *diagnostic.issues]
    if not diagnostic.selection_verified:
        reasons.append("selection-unverified")
    if composition is None or diagnostic.composition != composition:
        reasons.append("trust-composition-mismatch")
    return tuple(dict.fromkeys(reasons))
