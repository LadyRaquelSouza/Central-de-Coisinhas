"""Review structural coverage and declared review dates; never establish trust."""
from dataclasses import dataclass
from datetime import date
from .contract_layers import Composition, compose, MAX_LAYERS
from .environment import Environment
from .layer_coverage import check_reference_layers

# Provisional conservative ceiling for rolling-release reference review.
MAX_REVIEW_AGE_DAYS = 30


@dataclass(frozen=True)
class ContextReview:
    issues: tuple[str, ...]

    @property
    def structurally_reviewed(self):
        return not self.issues

    @property
    def safe_for_mutation(self):
        return False


def review_context(environment: Environment, composition: Composition, *, today: date):
    """Use explicit date for reproducible review; metadata is not authenticated.

    Reconstruct additive fields instead of trusting a cached Composition.
    No decision here may establish operational trust or waive restrictions.
    """
    if not isinstance(environment, Environment) or not isinstance(composition, Composition):
        raise ValueError("Invalid context")
    if type(today) is not date:
        raise ValueError("Invalid review date")
    layers = composition.contracts
    if not isinstance(layers, tuple) or not 1 <= len(layers) <= MAX_LAYERS:
        return ContextReview(("invalid-layer-set",))
    try:
        rebuilt = compose(layers[0], layers[1:], environment)
    except (ValueError, TypeError, AttributeError):
        return ContextReview(("invalid-layer-set",))
    issues = list(check_reference_layers(environment, rebuilt).issues)
    issues.extend(composition.issues)
    for field in ("protections", "dependencies", "native_packages"):
        if getattr(composition, field) != getattr(rebuilt, field):
            issues.append("composition-drift:" + field)
    for contract in layers:
        prefix = contract.contract_id + ":"
        if type(contract.reviewed_on) is not date:
            issues.append(prefix + "review-date-unavailable")
        else:
            age = (today - contract.reviewed_on).days
            if age < 0:
                issues.append(prefix + "review-date-future")
            elif age > MAX_REVIEW_AGE_DAYS:
                issues.append(prefix + "review-expired")
        if not contract.provenance:
            issues.append(prefix + "provenance-unavailable")
    return ContextReview(tuple(dict.fromkeys(issues)))
