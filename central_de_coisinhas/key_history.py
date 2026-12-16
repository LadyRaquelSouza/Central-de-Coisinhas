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
