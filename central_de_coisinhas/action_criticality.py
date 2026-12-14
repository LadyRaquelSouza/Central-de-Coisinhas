"""Action-specific positive evidence model; not an authorization interface."""
from dataclasses import dataclass
from enum import Enum
from .core import Action, Resource, Scope
from .registry import Registration
from .criticality import Classification, classify_systemd, classify_xdg
from .protection import Criticality
from .observed_protection import evaluate_observed


class Finding(str, Enum):
    PROTECTED = "protected"
    UNKNOWN = "unknown"
    CANDIDATE = "candidate"


@dataclass(frozen=True)
class Claim:
    resource: Resource
    action: Action
    # Explicit reviewed claim about this exact action, not package ownership.
    reference: str

    def __post_init__(self):
        Registration(self.resource)
        if not isinstance(self.action, Action):
            raise ValueError("Invalid action")
        if (not isinstance(self.reference, str) or not self.reference.strip()
                or len(self.reference) > 256 or not self.reference.isprintable()):
            raise ValueError("Invalid reference")


@dataclass(frozen=True)
class Review:
    resource: Resource
    action: Action
    finding: Finding
    classification: Classification
    reasons: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(resource, action, observation=None, composition=None, claims=()):
    """Separate a positive, untrusted claim from protection and unknowns.

    No claim establishes NONESSENTIAL. Restrictions always prevail, and a
    claim for another name, scope or operation never transfers automatically.
    """
    Registration(resource)
    if not isinstance(action, Action):
        raise ValueError("Invalid action")
    if (not isinstance(claims, tuple) or len(claims) > 4096
            or any(not isinstance(c, Claim) for c in claims)):
        raise ValueError("Invalid claims")
    keys = [(c.resource, c.action) for c in claims]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate action claim")
    classification = (classify_systemd(resource, observation)
                      if resource.adapter == "systemd" else classify_xdg(resource, observation))
    veto = evaluate_observed(resource, action, observation, composition)
    reasons = list(veto.reasons)
    protected = (classification.evidence.criticality is Criticality.ESSENTIAL
                 or any(r.startswith(("fundamental:", "contract:")) for r in reasons))
    matching = any(c.resource == resource and c.action is action for c in claims)
    finding = Finding.UNKNOWN
    if protected:
        finding = Finding.PROTECTED
    elif (matching and classification.evidence.identity_verified
          and "unsupported-resource-action" not in reasons):
        finding = Finding.CANDIDATE
        reasons.append("action-claim-untrusted")
    else:
        reasons.append("action-positive-evidence-insufficient")
    reasons.extend(("action-criticality-unestablished", "executor-not-available"))
    return Review(resource, action, finding, classification, tuple(dict.fromkeys(reasons)))
