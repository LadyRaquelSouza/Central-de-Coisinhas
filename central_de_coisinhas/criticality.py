"""Read-only classification from positive evidence; never infer nonessential."""
from dataclasses import dataclass
from .core import Resource
from .protection import Criticality, Evidence, FUNDAMENTAL
from .relations import UnitRelations
from .registry import Registration
from .inventory import valid_unit
from .xdg import Inventory, Eligibility, valid_id


@dataclass(frozen=True)
class Classification:
    evidence: Evidence
    identities: tuple[Resource, ...]
    reasons: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def _classify(resource, identities, verified, issues):
    reasons = list(issues)
    matches = tuple(dict.fromkeys(rule.reason for rule in FUNDAMENTAL
                                 if rule.resource in identities))
    reasons.extend("fundamental:" + reason for reason in matches)
    criticality = Criticality.ESSENTIAL if matches else Criticality.UNKNOWN
    if not matches:
        reasons.append("criticality-not-established")
    return Classification(Evidence(resource, criticality, verified),
                          identities, tuple(dict.fromkeys(reasons)))


def classify_systemd(resource: Resource, observation: UnitRelations | None = None):
    """Bind a loaded-unit observation to the requested scope and all its names.

    Relation completeness and freshness are separate gates. A positive match
    is a restriction, not proof that the observation itself is authentic.
    """
    if not isinstance(resource, Resource) or resource.adapter != "systemd":
        raise ValueError("Expected systemd resource")
    Registration(resource)
    identities = (resource,)
    if observation is None:
        return _classify(resource, identities, False, ("identity-unavailable",))
    if not isinstance(observation, UnitRelations):
        raise ValueError("Invalid unit observation")
    names = observation.aliases
    if (observation.scope is not resource.scope or observation.requested != resource.identifier
            or observation.load_state != "loaded" or not isinstance(names, tuple)
            or not 1 <= len(names) <= 1024
            or any(not valid_unit(name) for name in names)
            or len(set(names)) != len(names)
            or observation.canonical not in names or resource.identifier not in names):
        return _classify(resource, identities, False, ("identity-inconsistent",))
    try:
        resolved = tuple(Resource("systemd", resource.scope, name) for name in names)
        for candidate in resolved:
            Registration(candidate)
            if candidate.identifier.rsplit(".", 1)[1] != resource.identifier.rsplit(".", 1)[1]:
                raise ValueError("Alias type mismatch")
    except ValueError:
        return _classify(resource, identities, False, ("identity-unsupported",))
    return _classify(resource, tuple(dict.fromkeys((resource, *resolved))), True, ())


def classify_xdg(resource: Resource, inventory: Inventory | None = None):
    """Observe logical filename identity, not executable ownership or consumers."""
    if not isinstance(resource, Resource) or resource.adapter != "xdg":
        raise ValueError("Expected XDG resource")
    Registration(resource)
    if not valid_id(resource.identifier):
        raise ValueError("Invalid XDG identity")
    if inventory is None:
        return _classify(resource, (resource,), False, ("identity-unavailable",))
    if not isinstance(inventory, Inventory):
        raise ValueError("Invalid XDG inventory")
    matches = tuple(entry for entry in inventory.entries if entry.identifier == resource.identifier)
    verified = (inventory.complete is True and len(matches) == 1
                and matches[0].read_ok is True
                and matches[0].eligibility in (Eligibility.ELIGIBLE, Eligibility.HIDDEN,
                                               Eligibility.DESKTOP_EXCLUDED,
                                               Eligibility.EXECUTABLE_MISSING))
    return _classify(resource, (resource,), verified,
                     () if verified else ("identity-unverified",))
