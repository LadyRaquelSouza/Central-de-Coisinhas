"""Synthetic rotation history; no authenticated transition or durable trust."""
from dataclasses import dataclass
from .key_lifecycle import KeyValidity

MAX_HISTORY = 512


@dataclass(frozen=True)
class Rotation:
    previous: KeyValidity
    replacement: KeyValidity

    def __post_init__(self):
        if not isinstance(self.previous, KeyValidity) or not isinstance(self.replacement, KeyValidity):
            raise ValueError("Invalid rotation records")
        if (self.previous.signer_id != self.replacement.signer_id
                or self.previous.key_sha256 == self.replacement.key_sha256
                or self.replacement.revoked
                or self.replacement.valid_from <= self.previous.valid_from):
            raise ValueError("Invalid rotation transition")

    @property
    def safe_for_mutation(self):
        return False


def advance(history, transition):
    """Require continuity and never reuse a retired fingerprint in this history."""
    if (not isinstance(history, tuple) or len(history) >= MAX_HISTORY
            or not isinstance(transition, Rotation)):
        raise ValueError("Invalid rotation history")
    seen = set()
    previous = None
    for event in (*history, transition):
        if not isinstance(event, Rotation):
            raise ValueError("Invalid rotation event")
        if previous is None:
            seen.add(event.previous.key_sha256)
        elif event.previous != previous:
            raise ValueError("Rotation continuity mismatch")
        if event.replacement.key_sha256 in seen:
            raise ValueError("Retired fingerprint reused")
        seen.add(event.replacement.key_sha256)
        previous = event.replacement
    return (*history, transition)
