"""Separate local policy and positive technical prerequisites; deny by default."""
from dataclasses import dataclass
from .core import Action, Observation, Runtime, Startup
from .registry import Registry
from .action_criticality import review as review_criticality, Finding


@dataclass(frozen=True)
class Criterion:
    name: str
    satisfied: bool


@dataclass(frozen=True)
class Review:
    criteria: tuple[Criterion, ...]
    reasons: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(observation: Observation, action: Action, registry: Registry | None = None,
           *, identity_observation=None, composition=None, claims=()) -> Review:
    """Evaluate structural prerequisites independently; no result grants authority."""
    if not isinstance(observation, Observation) or not isinstance(action, Action):
        raise ValueError("Invalid operation observation")
    if registry is not None and not isinstance(registry, Registry):
        raise ValueError("Invalid registry")
    resource = observation.resource
    technical = review_criticality(resource, action, identity_observation, composition, claims)
    entry = next((e for e in registry.entries if e.resource == resource), None) if registry else None
    # Alias permissions never transfer; any explicit protection on an observed
    # alternate name is an additional restriction.
    alias_protected = registry is not None and any(
        e.policy.protected for e in registry.entries
        if e.resource != resource and e.resource in technical.classification.identities)
    runtime_known = observation.runtime in (Runtime.ACTIVE, Runtime.INACTIVE, Runtime.FAILED)
    startup_known = observation.startup in (Startup.ENABLED, Startup.DISABLED,
                                            Startup.STATIC, Startup.INDIRECT)
    startup_action = action in (Action.ENABLE, Action.DISABLE)
    criteria = (
        Criterion("registered-exact-resource", entry is not None),
        Criterion("explicit-local-policy", entry is not None and not entry.policy.protected
                  and action in entry.policy.allowed and not alias_protected),
        Criterion("supported-action", action in observation.supported
                  and "unsupported-resource-action" not in technical.reasons),
        Criterion("runtime-stable-known", runtime_known),
        Criterion("startup-known", startup_known),
        Criterion("startup-change-supported", not startup_action or
                  observation.startup in (Startup.ENABLED, Startup.DISABLED)),
        Criterion("structural-identity", technical.classification.evidence.identity_verified),
        Criterion("positive-action-candidate", technical.finding is Finding.CANDIDATE),
        Criterion("no-known-protection", technical.finding is not Finding.PROTECTED),
        Criterion("authenticated-evidence", False),
        Criterion("operational-revalidation", False),
    )
    reasons = [*technical.reasons]
    if alias_protected:
        reasons.append("criteria-alias-protected")
    reasons.extend("criteria:" + c.name for c in criteria if not c.satisfied)
    return Review(criteria, tuple(dict.fromkeys(reasons)))
