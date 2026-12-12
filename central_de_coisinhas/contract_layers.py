"""Additive composition of explicitly supplied contracts; never an authorization."""
from dataclasses import dataclass
from itertools import islice
from .contracts import Contract, Protection, AdditionalDependency
from .contract_store import compatibility
from .environment import Environment

MAX_LAYERS = 16


@dataclass(frozen=True)
class Composition:
    contracts: tuple[Contract, ...]
    protections: tuple[Protection, ...]
    dependencies: tuple[AdditionalDependency, ...]
    native_packages: tuple[str, ...]
    issues: tuple[str, ...]

    @property
    def compatible(self):
        return not self.issues

    @property
    def safe_for_mutation(self):
        return False


def compose(base: Contract, overlays, environment: Environment):
    """Base and overlays use the same distribution, with independent revisions.

    Incompatible overlays are reported, not silently discarded. Retain all
    supplied restrictions as conservative hints, even on mismatch; the result
    cannot be used to authorize anything. Selection/trust is a separate gate.
    """
    layers = (base, *tuple(islice(overlays, MAX_LAYERS)))
    if len(layers) > MAX_LAYERS or any(not isinstance(c, Contract) for c in layers):
        raise ValueError("Invalid contract layers")
    if len({c.contract_id for c in layers}) != len(layers):
        raise ValueError("Duplicate contract identity")
    if any(c.distribution_id != base.distribution_id for c in layers):
        raise ValueError("Mixed distribution layers")
    issues = []
    for c in layers:
        if c.schema_version not in (2, 3):
            issues.append(c.contract_id + ":unversioned-layer")
        issues.extend(c.contract_id + ":" + issue for issue in compatibility(c, environment).issues)
    return Composition(
        layers,
        tuple(dict.fromkeys(p for c in layers for p in c.protections)),
        tuple(dict.fromkeys(d for c in layers for d in c.dependencies)),
        tuple(sorted({p for c in layers for p in c.native_packages})),
        tuple(issues),
    )
