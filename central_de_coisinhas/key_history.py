"""Append-only descriptive lifecycle history, relative to a supplied baseline."""
from dataclasses import dataclass, replace
from .key_lifecycle import KeyValidity
from .key_rotation import Rotation, MAX_HISTORY


@dataclass(frozen=True)
class Revocation:
    previous: KeyValidity

    def __post_init__(self):
        if not isinstance(self.previous, KeyValidity) or self.previous.revoked:
            raise ValueError("Invalid revocation")


def replay(initial, events):
    if (not isinstance(initial, KeyValidity) or not isinstance(events, tuple)
            or len(events) > MAX_HISTORY):
        raise ValueError("Invalid lifecycle history")
    current = initial
    seen = {initial.key_sha256}
    for event in events:
        if not isinstance(event, (Rotation, Revocation)) or event.previous != current:
            raise ValueError("Lifecycle continuity mismatch")
        if isinstance(event, Revocation):
            current = replace(current, revoked=True)
        else:
            if event.replacement.key_sha256 in seen:
                raise ValueError("Retired fingerprint reused")
            current = event.replacement
            seen.add(current.key_sha256)
    return current


def extend(initial, previous, proposed):
    """Reject truncation or rewriting relative to the exact retained prefix."""
    replay(initial, previous)
    current = replay(initial, proposed)
    if len(proposed) < len(previous) or proposed[:len(previous)] != previous:
        raise ValueError("Lifecycle history regression")
    return current


@dataclass(frozen=True)
class HistoryEvidence:
    initial: KeyValidity
    retained: tuple
    proposed: tuple

    def current(self):
        return extend(self.initial, self.retained, self.proposed)


def bind_histories(records, histories):
    """Require exact current policies and distinct keys across supplied chains."""
    from .contract_signature import MAX_ANCHORS
    if (not isinstance(histories, tuple) or not 1 <= len(histories) <= MAX_ANCHORS
            or any(not isinstance(h, HistoryEvidence) for h in histories)):
        raise ValueError("Invalid history evidence")
    current = tuple(h.current() for h in histories)
    if len(set(current)) != len(current) or set(current) != set(records):
        raise ValueError("Lifecycle history policy mismatch")
    seen = set()
    for h in histories:
        keys = {h.initial.key_sha256}
        keys.update(e.replacement.key_sha256 for e in h.proposed if isinstance(e, Rotation))
        if seen & keys:
            raise ValueError("Cross-history fingerprint reuse")
        seen.update(keys)
