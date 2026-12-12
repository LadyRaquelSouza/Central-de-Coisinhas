"""Apply deny-only restrictions to observed identities, never grant authority."""
from .core import Resource, Action
from .contracts import Protection
from .protection import evaluate, Veto
from .criticality import classify_systemd, classify_xdg
from .contract_layers import Composition


def evaluate_observed(resource: Resource, action: Action, observation=None,
                      composition: Composition | None = None) -> Veto:
    """Reclassify raw observations rather than accepting caller classification.

    Composition is untrusted, additive evidence. Its issues are not waived.
    No freshness, authenticity or full-graph guarantee is implied.
    """
    if not isinstance(resource, Resource) or not isinstance(action, Action):
        raise ValueError("Invalid observed veto input")
    if composition is not None and not isinstance(composition, Composition):
        raise ValueError("Invalid composition")
    if resource.adapter == "systemd":
        classified = classify_systemd(resource, observation)
    elif resource.adapter == "xdg":
        classified = classify_xdg(resource, observation)
    else:
        return evaluate(resource, action)
    restrictions = () if composition is None else composition.protections
    # Validate every rule, including nonmatching rules, with the core veto.
    base = evaluate(resource, action, classified.evidence, restrictions)
    reasons = list(base.reasons)
    for rule in restrictions:
        if rule.resource in classified.identities:
            reasons.append("contract:" + rule.reason)
    reasons.extend(classified.reasons)
    if composition is None:
        reasons.append("contract-context-unavailable")
    else:
        reasons.extend("contract-context:" + issue for issue in composition.issues)
    # Candidate contracts never establish operational trust at this stage.
    reasons.append("operational-trust-unestablished")
    return Veto(tuple(dict.fromkeys(reasons)))
